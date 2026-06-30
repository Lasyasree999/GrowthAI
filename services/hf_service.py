"""
GrowthPilot AI — Hugging Face Model Service
=============================================
Wraps local transformer models for NLP tasks that don't require a
large language model: embeddings, sentiment, emotion, zero-shot
classification, summarisation, and keyword extraction.

Every model is **lazy-loaded** on first call and cached as an instance
attribute so startup remains fast.
"""

import logging
from typing import Any, Dict, List, Optional

import numpy as np

from config.settings import settings

logger = logging.getLogger(__name__)


class HFService:
    """Manages Hugging Face models and exposes high-level NLP methods."""

    def __init__(self) -> None:
        # Model slots — populated lazily
        self._embedding_model: Any = None
        self._sentiment_pipeline: Any = None
        self._emotion_pipeline: Any = None
        self._zero_shot_pipeline: Any = None
        self._summarisation_pipeline: Any = None
        self._keyword_pipeline: Any = None

    # ──────────────────────────────────────────────────────────────────
    # Private model loaders
    # ──────────────────────────────────────────────────────────────────

    def _load_embedding_model(self) -> Any:
        """Load SentenceTransformer for text embeddings."""
        if self._embedding_model is None:
            try:
                from sentence_transformers import SentenceTransformer
                logger.info("Loading embedding model: %s", settings.HF_EMBEDDING_MODEL)
                self._embedding_model = SentenceTransformer(settings.HF_EMBEDDING_MODEL)
                logger.info("Embedding model loaded successfully.")
            except Exception as exc:
                logger.error("Failed to load embedding model: %s", exc)
                raise
        return self._embedding_model

    def _load_sentiment_pipeline(self) -> Any:
        """Load sentiment-analysis pipeline."""
        if self._sentiment_pipeline is None:
            try:
                from transformers import pipeline
                logger.info("Loading sentiment model: %s", settings.HF_SENTIMENT_MODEL)
                self._sentiment_pipeline = pipeline(
                    "sentiment-analysis",
                    model=settings.HF_SENTIMENT_MODEL,
                    tokenizer=settings.HF_SENTIMENT_MODEL,
                    truncation=True,
                    max_length=512,
                )
                logger.info("Sentiment model loaded successfully.")
            except Exception as exc:
                logger.error("Failed to load sentiment model: %s", exc)
                raise
        return self._sentiment_pipeline

    def _load_emotion_pipeline(self) -> Any:
        """Load emotion-detection pipeline."""
        if self._emotion_pipeline is None:
            try:
                from transformers import pipeline
                logger.info("Loading emotion model: %s", settings.HF_EMOTION_MODEL)
                self._emotion_pipeline = pipeline(
                    "text-classification",
                    model=settings.HF_EMOTION_MODEL,
                    tokenizer=settings.HF_EMOTION_MODEL,
                    top_k=None,
                    truncation=True,
                    max_length=512,
                )
                logger.info("Emotion model loaded successfully.")
            except Exception as exc:
                logger.error("Failed to load emotion model: %s", exc)
                raise
        return self._emotion_pipeline

    def _load_zero_shot_pipeline(self) -> Any:
        """Load zero-shot classification pipeline."""
        if self._zero_shot_pipeline is None:
            try:
                from transformers import pipeline
                logger.info("Loading zero-shot model: %s", settings.HF_ZERO_SHOT_MODEL)
                self._zero_shot_pipeline = pipeline(
                    "zero-shot-classification",
                    model=settings.HF_ZERO_SHOT_MODEL,
                    tokenizer=settings.HF_ZERO_SHOT_MODEL,
                )
                logger.info("Zero-shot model loaded successfully.")
            except Exception as exc:
                logger.error("Failed to load zero-shot model: %s", exc)
                raise
        return self._zero_shot_pipeline

    def _load_summarisation_pipeline(self) -> Any:
        """Load summarisation pipeline."""
        if self._summarisation_pipeline is None:
            try:
                from transformers import pipeline
                logger.info("Loading summarisation model: %s", settings.HF_SUMMARIZATION_MODEL)
                self._summarisation_pipeline = pipeline(
                    "summarization",
                    model=settings.HF_SUMMARIZATION_MODEL,
                    tokenizer=settings.HF_SUMMARIZATION_MODEL,
                )
                logger.info("Summarisation model loaded successfully.")
            except Exception as exc:
                logger.error("Failed to load summarisation model: %s", exc)
                raise
        return self._summarisation_pipeline

    def _load_keyword_pipeline(self) -> Any:
        """Load keyphrase-extraction pipeline."""
        if self._keyword_pipeline is None:
            try:
                from transformers import (
                    AutoTokenizer,
                    AutoModelForTokenClassification,
                    TokenClassificationPipeline,
                )
                logger.info("Loading keyword model: %s", settings.HF_KEYWORD_MODEL)
                tokenizer = AutoTokenizer.from_pretrained(settings.HF_KEYWORD_MODEL)
                model = AutoModelForTokenClassification.from_pretrained(settings.HF_KEYWORD_MODEL)
                self._keyword_pipeline = TokenClassificationPipeline(
                    model=model,
                    tokenizer=tokenizer,
                    aggregation_strategy="simple",
                )
                logger.info("Keyword model loaded successfully.")
            except Exception as exc:
                logger.error("Failed to load keyword model: %s", exc)
                raise
        return self._keyword_pipeline

    # ──────────────────────────────────────────────────────────────────
    # Public NLP methods
    # ──────────────────────────────────────────────────────────────────

    def get_embeddings(self, texts: List[str]) -> np.ndarray:
        """Encode a list of strings into dense 384-d vectors.

        Args:
            texts: List of text strings to embed.

        Returns:
            A numpy array of shape ``(N, 384)`` with dtype ``float32``.
        """
        try:
            model = self._load_embedding_model()
            embeddings = model.encode(
                texts,
                show_progress_bar=False,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            return embeddings.astype(np.float32)
        except Exception as exc:
            logger.error("Embedding generation failed: %s", exc)
            # Return zero vectors as a safe fallback
            return np.zeros((len(texts), 384), dtype=np.float32)

    def analyze_sentiment(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Run sentiment analysis on a batch of texts.

        The upstream ``cardiffnlp/twitter-roberta-base-sentiment`` model
        emits labels ``LABEL_0`` (negative), ``LABEL_1`` (neutral), and
        ``LABEL_2`` (positive).  This method maps them to human-readable
        names.

        Args:
            texts: Texts to analyse.

        Returns:
            List of dicts with keys ``label`` (Positive/Negative/Neutral)
            and ``score`` (float, 0-1).
        """
        _label_map = {
            "LABEL_0": "Negative",
            "LABEL_1": "Neutral",
            "LABEL_2": "Positive",
        }
        try:
            pipe = self._load_sentiment_pipeline()
            raw_results = pipe(texts)
            results: List[Dict[str, Any]] = []
            for item in raw_results:
                # `item` may be a dict or a list depending on batch behaviour
                if isinstance(item, list):
                    item = item[0]
                label = _label_map.get(item["label"], item["label"])
                results.append({
                    "label": label,
                    "score": round(float(item["score"]), 4),
                })
            return results
        except Exception as exc:
            logger.error("Sentiment analysis failed: %s", exc)
            return [{"label": "Neutral", "score": 0.0} for _ in texts]

    def detect_emotion(self, texts: List[str]) -> List[Dict[str, Any]]:
        """Detect emotions in a batch of texts.

        Args:
            texts: Texts to analyse.

        Returns:
            List of dicts with keys ``emotion`` (dominant emotion) and
            ``scores`` (dict mapping each emotion to its score).
        """
        try:
            pipe = self._load_emotion_pipeline()
            raw_results = pipe(texts)
            results: List[Dict[str, Any]] = []
            for item in raw_results:
                # item is a list of dicts [{label, score}, ...]
                if isinstance(item, dict):
                    item = [item]
                scores = {
                    entry["label"]: round(float(entry["score"]), 4)
                    for entry in item
                }
                dominant = max(scores, key=scores.get)
                results.append({
                    "emotion": dominant,
                    "scores": scores,
                })
            return results
        except Exception as exc:
            logger.error("Emotion detection failed: %s", exc)
            return [{"emotion": "neutral", "scores": {}} for _ in texts]

    def classify_zero_shot(
        self,
        text: str,
        labels: List[str],
    ) -> Dict[str, Any]:
        """Classify a text into one or more candidate labels.

        Args:
            text:   The text to classify.
            labels: Candidate label strings.

        Returns:
            Dict with ``labels`` and ``scores`` lists (sorted by
            descending confidence).
        """
        try:
            pipe = self._load_zero_shot_pipeline()
            result = pipe(text, candidate_labels=labels)
            return {
                "labels": result["labels"],
                "scores": [round(float(s), 4) for s in result["scores"]],
            }
        except Exception as exc:
            logger.error("Zero-shot classification failed: %s", exc)
            return {
                "labels": labels,
                "scores": [0.0] * len(labels),
            }

    def summarize(
        self,
        text: str,
        max_length: int = 150,
        min_length: int = 30,
    ) -> str:
        """Produce an abstractive summary of the input text.

        If the text is shorter than ``min_length`` characters it is
        returned unchanged, as there is nothing meaningful to compress.

        Args:
            text:       The text to summarise.
            max_length: Maximum token length of the summary.
            min_length: Minimum token length of the summary.

        Returns:
            The summarised text string.
        """
        if len(text.split()) < min_length:
            return text

        try:
            pipe = self._load_summarisation_pipeline()
            # BART-large-CNN has a 1024 token input limit; we truncate long
            # texts to stay safely within it.
            truncated = " ".join(text.split()[:900])
            result = pipe(
                truncated,
                max_length=max_length,
                min_length=min_length,
                do_sample=False,
            )
            return result[0]["summary_text"]
        except Exception as exc:
            logger.error("Summarisation failed: %s", exc)
            # Fallback: return the first few sentences
            sentences = text.split(". ")
            return ". ".join(sentences[:3]) + "."

    def extract_keywords(self, text: str) -> List[Dict[str, Any]]:
        """Extract keyphrases from the given text.

        Args:
            text: The input text.

        Returns:
            A deduplicated list of dicts with ``keyword`` and ``score``
            keys, sorted by descending score.
        """
        try:
            pipe = self._load_keyword_pipeline()
            # Truncate to avoid token-length issues
            truncated = " ".join(text.split()[:450])
            raw = pipe(truncated)

            # Deduplicate and aggregate
            seen: Dict[str, float] = {}
            for entry in raw:
                word = entry["word"].strip()
                if not word:
                    continue
                score = float(entry["score"])
                if word.lower() in seen:
                    seen[word.lower()] = max(seen[word.lower()], score)
                else:
                    seen[word.lower()] = score

            keywords = sorted(
                [{"keyword": k, "score": round(v, 4)} for k, v in seen.items()],
                key=lambda x: x["score"],
                reverse=True,
            )
            return keywords
        except Exception as exc:
            logger.error("Keyword extraction failed: %s", exc)
            return []


# ── Module-level singleton ──────────────────────────────────────────
hf_service = HFService()
