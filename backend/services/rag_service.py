"""
RAG pipeline — greets first, then retrieves + generates.
Supports: groq | openai | huggingface | ollama | fallback
"""
import uuid, json, re
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from backend.models.database_models import User, QueryLog
from backend.models.schemas import QueryRequest, QueryResponse
from backend.services.vector_service import VectorService
from backend.services.rbac_service import RBACService
from backend.config import settings
from loguru import logger


# ── Greeting patterns ─────────────────────────────────────────────────────────
GREETING_PATTERNS = re.compile(
    r"^\s*(hi|hello|hey|howdy|good\s*(morning|afternoon|evening)|"
    r"greetings|what'?s\s*up|sup|hiya|yo)\s*[!.,]*\s*$",
    re.IGNORECASE,
)

GREETING_RESPONSES = {
    "admin":     "Hello {name}! 👋 You have full system access. Ask me anything "
                 "about uploaded documents, user activity, or system policies.",
    "hr":        "Hello {name}! 👋 I can help with HR policies, employee documents, "
                 "and onboarding materials. What would you like to know?",
    "finance":   "Hello {name}! 👋 I can help with financial reports, budget policies, "
                 "and expense guidelines. What would you like to know?",
    "manager":   "Hello {name}! 👋 I can help with team policies and documents "
                 "accessible to your role. What would you like to know?",
    "team_lead": "Hello {name}! 👋 I can help with documents accessible to your team. "
                 "What would you like to know?",
    "employee":  "Hello {name}! 👋 I can help with company policies and documents "
                 "you have access to. What would you like to know?",
    "intern":    "Hello {name}! 👋 Welcome! I can help with documents and policies "
                 "available to you. Feel free to ask anything.",
}

OUT_OF_SCOPE_PATTERNS = re.compile(
    r"^\s*(weather|stock\s*price|sports?\s*score|cricket|football\s*score|"
    r"movie\s*review|recipe\s*for|tell\s*me\s*a\s*joke|capital\s*of\s*\w+|"
    r"who\s*is\s*the\s*president|tell\s*me\s*a\s*story)\s*",
    re.IGNORECASE,
)

# ── Groq endpoint (OpenAI-compatible) ─────────────────────────────────────────
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


class RAGService:

    def __init__(self):
        self.vector_svc = VectorService()

    async def query(
        self,
        request: QueryRequest,
        user: User,
        db: AsyncSession,
    ) -> QueryResponse:
        query_id = str(uuid.uuid4())
        question = request.question.strip()

        # ── Step 1: Greeting intercept ────────────────────────────────────────
        if GREETING_PATTERNS.match(question):
            template = GREETING_RESPONSES.get(
                user.role.value,
                "Hello {name}! 👋 How can I help you today?"
            )
            answer = template.format(name=user.username.capitalize())
            await self._log(db, query_id, user.id, question, answer, "greeting")
            return QueryResponse(
                answer=answer, sources=[], confidence=1.0, query_id=query_id,
            )

        # ── Step 2: Out-of-scope intercept ────────────────────────────────────
        if OUT_OF_SCOPE_PATTERNS.match(question):
            answer = (
                "I'm a secure company document assistant. "
                "I can only answer questions about your company documents and policies. "
                "Please ask me something related to your work."
            )
            await self._log(db, query_id, user.id, question, answer, "out_of_scope")
            return QueryResponse(
                answer=answer, sources=[], confidence=1.0, query_id=query_id,
            )

        # ── Step 3: RBAC — get accessible document IDs ───────────────────────
        accessible_ids = await RBACService.get_accessible_document_ids(user, db)
        if not accessible_ids:
            answer = (
                "You don't currently have access to any documents. "
                "Please contact your administrator to grant document access."
            )
            await self._log(db, query_id, user.id, question, answer, "denied")
            return QueryResponse(
                answer=answer, sources=[], confidence=0.0, query_id=query_id,
            )

        # ── Step 4: Vector similarity search ─────────────────────────────────
        chunks = await self.vector_svc.similarity_search(
            query=question,
            accessible_doc_ids=accessible_ids,
            top_k=request.top_k,
        )
        if not chunks:
            answer = (
                "I don't currently have access to that information. "
                "The documents available to your role don't contain "
                "a relevant answer to your question."
            )
            await self._log(db, query_id, user.id, question, answer, "no_results")
            return QueryResponse(
                answer=answer, sources=[], confidence=0.0, query_id=query_id,
            )

        # ── Step 5: Build context + fix confidence score ──────────────────────
        context_parts = []
        sources = list({c["metadata"].get("filename", "Unknown") for c in chunks})

        # ChromaDB cosine distance → similarity (0 to 1)
        # cosine distance range: 0 (identical) to 2 (opposite)
        # similarity = 1 - (distance / 2)
        raw_scores = [c["score"] for c in chunks]
        similarity_scores = []
        for s in raw_scores:
            if 0.0 <= s <= 1.0:
                # Already a similarity score (some configs return this)
                similarity_scores.append(s)
            else:
                # L2 or cosine distance — convert to 0-1 similarity
                similarity_scores.append(max(0.0, 1.0 - (abs(s) / 2.0)))

        avg_confidence = sum(similarity_scores) / len(similarity_scores)

        for i, chunk in enumerate(chunks, 1):
            fname = chunk["metadata"].get("filename", "document")
            context_parts.append(
                f"[Source {i} — {fname}]\n{chunk['content']}"
            )
        context = "\n\n---\n\n".join(context_parts)

        # ── Step 6: Enterprise-safe prompt ───────────────────────────────────
        prompt = f"""You are a secure enterprise AI assistant for a company.

STRICT RULES:
1. Answer ONLY using the CONTEXT provided below. Never use outside knowledge.
2. Never hallucinate or invent facts not present in the context.
3. Never reveal information from documents the user has not been granted access to.
4. If the answer is not clearly in the context, respond:
   "I don't currently have access to that information."
5. Keep responses professional, well-structured, and concise.
6. When referencing content, mention the source document name.

AUTHORISED CONTEXT:
{context}

QUESTION (from {user.role.value} — {user.username}):
{question}

ANSWER:"""

        # ── Step 7: LLM call ──────────────────────────────────────────────────
        answer = await self._call_llm(prompt, context, question)

        # ── Step 8: Audit log ─────────────────────────────────────────────────
        doc_ids = list({c["metadata"].get("doc_id") for c in chunks})
        await self._log(db, query_id, user.id, question, answer, "success", doc_ids)
        logger.info(
            f"✅ Query by {user.username} ({user.role.value}) | "
            f"provider={settings.LLM_PROVIDER} | "
            f"confidence={avg_confidence:.2f} | "
            f"chunks={len(chunks)} | docs={sources}"
        )

        return QueryResponse(
            answer=answer,
            sources=sources,
            confidence=round(avg_confidence, 3),
            query_id=query_id,
        )

    # ── LLM router ────────────────────────────────────────────────────────────

    async def _call_llm(self, prompt: str, context: str, question: str) -> str:
        provider = settings.LLM_PROVIDER.strip().lower()
        logger.debug(f"LLM provider: {provider}")

        if provider == "groq":
            if not settings.GROQ_API_KEY:
                logger.warning("⚠️  GROQ_API_KEY is empty — using smart fallback")
                return self._smart_fallback(context, question)
            return await self._groq(prompt)

        elif provider == "openai":
            if not settings.OPENAI_API_KEY:
                logger.warning("⚠️  OPENAI_API_KEY is empty — using smart fallback")
                return self._smart_fallback(context, question)
            return await self._openai(prompt)

        elif provider == "ollama":
            return await self._ollama(prompt)

        elif provider == "huggingface":
            return await self._huggingface(prompt)

        else:
            logger.info("LLM_PROVIDER=fallback — using smart fallback summariser")
            return self._smart_fallback(context, question)

    # ── Groq (OpenAI-compatible, very fast, free tier available) ─────────────

    async def _groq(self, prompt: str) -> str:
        """
        Groq uses the OpenAI-compatible API.
        Free models: llama-3.3-70b-versatile, mixtral-8x7b-32768, gemma2-9b-it
        Get key: https://console.groq.com
        """
        import httpx
        headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type":  "application/json",
        }
        body = {
            "model":       settings.GROQ_MODEL,
            "messages": [
                {
                    "role":    "system",
                    "content": (
                        "You are a secure enterprise AI assistant. "
                        "Answer only from the provided context. "
                        "Never hallucinate. Be professional and concise."
                    ),
                },
                {
                    "role":    "user",
                    "content": prompt,
                },
            ],
            "temperature": 0.1,          # low = more factual, less creative
            "max_tokens":  1024,
            "top_p":       1,
            "stream":      False,
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    GROQ_API_URL, headers=headers, json=body
                )
                resp.raise_for_status()
                answer = resp.json()["choices"][0]["message"]["content"].strip()
                logger.info(
                    f"Groq response: model={settings.GROQ_MODEL} | "
                    f"tokens={resp.json().get('usage', {}).get('total_tokens', '?')}"
                )
                return answer

        except httpx.HTTPStatusError as e:
            logger.error(f"Groq HTTP error {e.response.status_code}: {e.response.text}")
            if e.response.status_code == 401:
                return "❌ Groq API key is invalid. Please check GROQ_API_KEY in your .env file."
            elif e.response.status_code == 429:
                return "⏳ Groq rate limit reached. Please wait a moment and try again."
            return self._smart_fallback("", "")

        except httpx.TimeoutException:
            logger.error("Groq request timed out")
            return "⌛ The request timed out. Please try again."

        except Exception as e:
            logger.error(f"Groq unexpected error: {e}")
            return self._smart_fallback("", "")

    # ── OpenAI ────────────────────────────────────────────────────────────────

    async def _openai(self, prompt: str) -> str:
        import httpx
        headers = {
            "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
            "Content-Type":  "application/json",
        }
        body = {
            "model":       getattr(settings, "OPENAI_MODEL", "gpt-3.5-turbo"),
            "messages":    [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens":  800,
        }
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers=headers, json=body,
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as e:
            logger.error(f"OpenAI error: {e}")
            return self._smart_fallback("", "")

    # ── Ollama (local) ────────────────────────────────────────────────────────

    async def _ollama(self, prompt: str) -> str:
        import httpx
        base_url   = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
        model_name = getattr(settings, "OLLAMA_MODEL", "llama3")
        try:
            async with httpx.AsyncClient(timeout=60) as client:
                resp = await client.post(
                    f"{base_url}/api/generate",
                    json={"model": model_name, "prompt": prompt, "stream": False},
                )
                resp.raise_for_status()
                return resp.json()["response"].strip()
        except Exception as e:
            logger.error(f"Ollama error: {e}")
            return self._smart_fallback("", "")

    # ── HuggingFace (local CPU) ───────────────────────────────────────────────

    async def _huggingface(self, prompt: str) -> str:
        try:
            import asyncio
            from transformers import pipeline
            model_name = getattr(settings, "HF_MODEL_NAME", "google/flan-t5-base")

            def _run():
                pipe   = pipeline("text2text-generation", model=model_name, max_new_tokens=400)
                result = pipe(prompt[:2000])
                return result[0]["generated_text"].strip()

            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(None, _run)
        except Exception as e:
            logger.error(f"HuggingFace error: {e}")
            return self._smart_fallback("", "")

    # ── Smart fallback — readable answer without any LLM ─────────────────────

    def _smart_fallback(self, context: str, question: str) -> str:
        """Extracts clean readable text from chunks when no LLM is available."""
        if not context or not context.strip():
            return "I don't currently have access to that information."

        lines = []
        for line in context.split("\n"):
            stripped = line.strip()
            # Skip chunk headers and separators
            if (stripped.startswith("[Source")
                    or stripped == "---"
                    or not stripped):
                continue
            lines.append(stripped)

        if not lines:
            return "I don't currently have access to that information."

        text  = " ".join(lines)
        words = text.split()
        summary = " ".join(words[:150])
        if len(words) > 150:
            summary += "…"

        return (
            f"Based on the available documents:\n\n{summary}\n\n"
            f"_ℹ️ Configure `LLM_PROVIDER=groq` with your `GROQ_API_KEY` "
            f"in `.env` for AI-powered answers._"
        )

    # ── Audit log ─────────────────────────────────────────────────────────────

    async def _log(
        self,
        db: AsyncSession,
        query_id: str,
        user_id: str,
        question: str,
        response: str,
        status: str,
        doc_ids: List[str] = None,
    ):
        log = QueryLog(
            id=query_id,
            user_id=user_id,
            query=question,
            response=response,
            documents_used=json.dumps(doc_ids or []),
            status=status,
        )
        db.add(log)
        await db.commit()