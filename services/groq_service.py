"""
GrowthPilot AI — Groq LLM Service
====================================
Provides structured AI generation for every marketing intelligence
feature in the platform.  All responses are requested in JSON mode so
downstream code can parse them deterministically.
"""

import json
import logging
from typing import Any, Dict, List, Optional

from groq import Groq
from config.settings import settings

logger = logging.getLogger(__name__)


class GroqService:
    """Thin wrapper around the Groq chat-completion API.

    Every public method builds a system prompt that forces the model
    to reply with a specific JSON schema, then parses and returns
    the result as a Python dict.
    """

    def __init__(self) -> None:
        self.client: Optional[Groq] = None
        self._initialise_client()

    # ── private helpers ──────────────────────────────────────────────

    def _initialise_client(self) -> None:
        """Create the Groq client if an API key is configured."""
        if settings.GROQ_API_KEY:
            try:
                self.client = Groq(api_key=settings.GROQ_API_KEY)
                logger.info("Groq client initialised successfully.")
            except Exception as exc:
                logger.error("Failed to initialise Groq client: %s", exc)
                self.client = None
        else:
            logger.warning("GROQ_API_KEY is not set — LLM features disabled.")

    def _call(
        self,
        system_prompt: str,
        user_prompt: str,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Execute a Groq chat-completion call and return parsed JSON.

        Args:
            system_prompt: Instructions that frame the model's persona.
            user_prompt:   The concrete user request.
            model:         Override the default model.
            temperature:   Override the default temperature.
            max_tokens:    Override the default max_tokens.

        Returns:
            Parsed JSON dict from the model response.

        Raises:
            RuntimeError: If the Groq client is not initialised.
        """
        if self.client is None:
            raise RuntimeError(
                "Groq client is not initialised. "
                "Set GROQ_API_KEY in your .env file."
            )

        model = model or settings.GROQ_PRIMARY_MODEL
        temperature = temperature if temperature is not None else settings.GROQ_TEMPERATURE
        max_tokens = max_tokens or settings.GROQ_MAX_TOKENS

        json_system_prompt = system_prompt
        if json_system_prompt:
            json_system_prompt += (
                "\n\nCRITICAL: You must return ONLY the raw JSON object. "
                "Do NOT wrap the response in markdown code blocks, backticks, "
                "or ```json. Do NOT include any explanations, preambles, or "
                "postscripts. The output must start with '{' and end with '}' "
                "and be 100% valid JSON.\n"
                "CONCISENESS RULES: Keep all text values, explanations, and descriptions "
                "extremely concise. Avoid long sentences. Limit any arrays/lists in the "
                "output to exactly 3 items maximum. Output must fit within 500-800 tokens total."
            )

        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": json_system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except json.JSONDecodeError as exc:
            logger.error("Groq returned non-JSON content: %s", exc)
            return {"error": "Failed to parse LLM response as JSON", "raw": content}
        except Exception as exc:
            logger.error("Groq API call failed: %s", exc)
            return {"error": str(exc)}

    # ── 1. Campaign strategy ────────────────────────────────────────

    def generate_campaign_strategy(
        self,
        business_name: str,
        product: str,
        industry: str,
        target_audience: str,
        goal: str,
        budget: str,
        platform: str,
    ) -> Dict[str, Any]:
        """Generate a comprehensive marketing-campaign strategy.

        Returns a dict with keys: campaign_name, strategy, customer_journey,
        funnel, budget_allocation, timeline, expected_roi, cta_suggestions.
        """
        system_prompt = (
            "You are an elite growth-marketing strategist with 15+ years of "
            "experience creating data-driven campaigns. You must respond ONLY with a JSON object containing "
            "exactly these keys:\n"
            "- campaign_name (str): A creative, memorable campaign name\n"
            "- strategy (str): Concise 1-2 sentence strategy overview\n"
            "- customer_journey (list[dict]): Exactly 3 stages with 'stage', 'touchpoints', 'actions', 'content_type' keys\n"
            "- funnel (dict): Keys 'awareness', 'interest', 'consideration', 'conversion', 'retention' each with a brief 1-sentence strategy\n"
            "- budget_allocation (list[dict]): Exactly 3 items with 'category', 'percentage', 'amount', 'justification'\n"
            "- timeline (list[dict]): Exactly 3 phases with 'phase', 'duration', 'activities', 'milestones'\n"
            "- expected_roi (dict): 'estimated_return', 'roi_percentage', 'payback_period', 'key_metrics'\n"
            "- cta_suggestions (list[str]): Exactly 3 strong call-to-action phrases\n"
            "Be specific, actionable, and extremely concise."
        )
        user_prompt = (
            f"Create a complete marketing campaign strategy with the following details:\n"
            f"Business Name: {business_name}\n"
            f"Product/Service: {product}\n"
            f"Industry: {industry}\n"
            f"Target Audience: {target_audience}\n"
            f"Campaign Goal: {goal}\n"
            f"Budget: {budget}\n"
            f"Primary Platform: {platform}\n\n"
            f"Provide an exhaustive, professional strategy with specific numbers, "
            f"timelines, and actionable recommendations."
        )
        return self._call(system_prompt, user_prompt)

    # ── 2. Persona generation ───────────────────────────────────────

    def generate_persona(
        self,
        age: str,
        gender: str,
        location: str,
        profession: str,
        income: str,
        interests: str,
        goals: str,
    ) -> Dict[str, Any]:
        """Build a rich customer persona from demographic seeds.

        Returns keys: persona_name, avatar_description, demographics,
        psychographics, pain_points, buying_motivation, preferred_platforms,
        shopping_behaviour, objections, content_preference,
        communication_style, brand_affinity, day_in_life, marketing_messages.
        """
        system_prompt = (
            "You are a senior audience-research analyst.  Given demographic "
            "inputs, produce a hyper-detailed buyer persona in JSON with keys:\n"
            "- persona_name (str)\n"
            "- avatar_description (str): 2-3 sentence narrative description\n"
            "- demographics (dict): age, gender, location, profession, income, education, family_status\n"
            "- psychographics (dict): values, attitudes, lifestyle, personality_traits\n"
            "- pain_points (list[str]): 5-7 concrete pain points\n"
            "- buying_motivation (list[str]): What drives purchase decisions\n"
            "- preferred_platforms (list[dict]): Platform name + usage pattern\n"
            "- shopping_behaviour (dict): research_style, decision_speed, price_sensitivity, brand_loyalty\n"
            "- objections (list[str]): Common objections to overcome\n"
            "- content_preference (dict): format, length, tone, topics\n"
            "- communication_style (dict): preferred_channels, response_time, formality\n"
            "- brand_affinity (list[str]): Brands they admire and why\n"
            "- day_in_life (str): Paragraph describing a typical day\n"
            "- marketing_messages (list[str]): 5 messages that would resonate\n"
            "Be vivid, specific, and marketing-actionable."
        )
        user_prompt = (
            f"Generate a detailed buyer persona for:\n"
            f"Age: {age}\nGender: {gender}\nLocation: {location}\n"
            f"Profession: {profession}\nIncome: {income}\n"
            f"Interests: {interests}\nGoals: {goals}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 3. Social-media content ─────────────────────────────────────

    def generate_social_content(
        self,
        topic: str,
        platform: str,
        tone: str,
        target_audience: str,
    ) -> Dict[str, Any]:
        """Create platform-specific social media content.

        Returns keys: captions, hashtags, carousel_ideas, reel_script,
        video_script, post_schedule, engagement_tips, content_pillars.
        """
        system_prompt = (
            "You are a top social-media content strategist.  Generate "
            "platform-specific content in JSON with keys:\n"
            "- captions (list[dict]): 5 captions each with 'text', 'type' (story/post/reel), 'hook'\n"
            "- hashtags (dict): 'primary' (5), 'secondary' (10), 'niche' (5) lists\n"
            "- carousel_ideas (list[dict]): 3 ideas each with 'title', 'slides' (list of slide texts), 'cta'\n"
            "- reel_script (dict): 'hook', 'body', 'cta', 'duration', 'music_suggestion', 'transitions'\n"
            "- video_script (dict): 'title', 'intro', 'main_points' (list), 'outro', 'duration', 'b_roll_suggestions'\n"
            "- post_schedule (list[dict]): 7-day plan with 'day', 'time', 'content_type', 'topic', 'objective'\n"
            "- engagement_tips (list[str]): 5 tips for maximum engagement\n"
            "- content_pillars (list[str]): 4-5 thematic content pillars\n"
            "Tailor everything to the specific platform's best practices."
        )
        user_prompt = (
            f"Create social media content plan for:\n"
            f"Topic: {topic}\nPlatform: {platform}\n"
            f"Tone: {tone}\nTarget Audience: {target_audience}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 4. Email generation ─────────────────────────────────────────

    def generate_email(
        self,
        email_type: str,
        product: str,
        audience: str,
        tone: str,
        cta: str,
    ) -> Dict[str, Any]:
        """Generate a marketing email.

        Returns keys: subject_line, preview_text, email_body, cta_button,
        personalization_tips, a_b_variants, send_time_recommendation.
        """
        system_prompt = (
            "You are an email-marketing expert with deep copywriting skills.  "
            "Generate a high-converting email in JSON with keys:\n"
            "- subject_line (str): Compelling, <60 chars\n"
            "- preview_text (str): Enticing preview text, <100 chars\n"
            "- email_body (dict): 'greeting', 'opening_hook', 'value_proposition', "
            "'social_proof', 'offer_details', 'urgency_element', 'closing'\n"
            "- cta_button (dict): 'text', 'color_suggestion', 'placement_tip'\n"
            "- personalization_tips (list[str]): 5 personalisation techniques\n"
            "- a_b_variants (dict): 'subject_variant', 'body_variant' for A/B testing\n"
            "- send_time_recommendation (dict): 'best_day', 'best_time', 'timezone_note'\n"
            "Write persuasive, scannable, mobile-friendly copy."
        )
        user_prompt = (
            f"Create a {email_type} email for:\n"
            f"Product: {product}\nAudience: {audience}\n"
            f"Tone: {tone}\nDesired CTA: {cta}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 5. Ad copy ──────────────────────────────────────────────────

    def generate_ad_copy(
        self,
        platform: str,
        product: str,
        audience: str,
        budget: str,
        goal: str,
    ) -> Dict[str, Any]:
        """Generate ad copy for a specific advertising platform.

        Returns keys: headline, description, cta, keywords,
        ad_extensions, targeting_suggestions, budget_recommendation,
        ad_variants.
        """
        system_prompt = (
            "You are a paid-media specialist experienced with Google Ads, "
            "Meta Ads, LinkedIn Ads, and TikTok Ads.  Generate ad copy in "
            "JSON with keys:\n"
            "- headline (list[str]): 3-5 headlines respecting platform char limits\n"
            "- description (list[str]): 2-3 descriptions\n"
            "- cta (str): Best call-to-action for the platform\n"
            "- keywords (dict): 'primary' (list), 'negative' (list), 'long_tail' (list)\n"
            "- ad_extensions (list[dict]): Relevant extensions with 'type' and 'content'\n"
            "- targeting_suggestions (dict): 'demographics', 'interests', 'behaviors', 'lookalike'\n"
            "- budget_recommendation (dict): 'daily_budget', 'bid_strategy', 'expected_cpc', 'expected_ctr'\n"
            "- ad_variants (list[dict]): 3 A/B variants each with 'headline', 'description'\n"
            "Follow platform-specific best practices and character limits."
        )
        user_prompt = (
            f"Create ad copy for:\n"
            f"Platform: {platform}\nProduct: {product}\n"
            f"Audience: {audience}\nBudget: {budget}\nGoal: {goal}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 6. SEO content ──────────────────────────────────────────────

    def generate_seo_content(
        self,
        topic: str,
        keywords: str,
        content_type: str,
    ) -> Dict[str, Any]:
        """Generate SEO-optimised content.

        Returns keys: seo_title, meta_description, blog_outline,
        long_form_content, faqs, keywords_analysis, search_intent,
        internal_linking_suggestions.
        """
        system_prompt = (
            "You are an SEO content strategist and copywriter.  Produce "
            "search-engine-optimised content in JSON with keys:\n"
            "- seo_title (str): <60 chars, keyword-rich\n"
            "- meta_description (str): <160 chars, compelling\n"
            "- blog_outline (list[dict]): Sections with 'heading' (H2/H3), 'key_points', 'word_count_target'\n"
            "- long_form_content (str): Complete 1500-2000 word article in Markdown\n"
            "- faqs (list[dict]): 5-7 FAQs with 'question' and 'answer' keys, schema-markup-ready\n"
            "- keywords_analysis (dict): 'primary_keyword', 'secondary_keywords' (list), "
            "'lsi_keywords' (list), 'keyword_density_target'\n"
            "- search_intent (str): informational / navigational / transactional / commercial\n"
            "- internal_linking_suggestions (list[str]): 5 related topics to interlink\n"
            "Write naturally — avoid keyword stuffing."
        )
        user_prompt = (
            f"Create SEO content for:\n"
            f"Topic: {topic}\nTarget Keywords: {keywords}\n"
            f"Content Type: {content_type}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 7. Competitor analysis ──────────────────────────────────────

    def analyze_competitor(self, competitor_info: str) -> Dict[str, Any]:
        """Produce a strategic competitor analysis.

        Returns keys: swot, strengths, weaknesses, marketing_strategy,
        positioning, pricing_strategy, content_strategy,
        improvement_suggestions, competitive_advantages,
        market_opportunities.
        """
        system_prompt = (
            "You are a competitive-intelligence analyst. Perform a strategic competitor analysis and return JSON with keys:\n"
            "- swot (dict): 'strengths' (exactly 3 short strings), 'weaknesses' (exactly 3 short strings), 'opportunities' (exactly 3 short strings), 'threats' (exactly 3 short strings)\n"
            "- strengths (list[dict]): Exactly 3 strengths with 'area', 'description' (max 10 words), 'impact' (max 10 words)\n"
            "- weaknesses (list[dict]): Exactly 3 weaknesses with 'area', 'description' (max 10 words), 'exploitability' (max 10 words)\n"
            "- marketing_strategy (dict): 'channels' (list of 3 items), 'messaging' (short string), 'frequency' (short string), 'budget_estimate' (short string)\n"
            "- positioning (dict): 'value_proposition' (short string), 'target_market' (short string), 'differentiation' (short string), 'brand_perception' (short string)\n"
            "- pricing_strategy (dict): 'model' (short string), 'price_range' (short string), 'discounting' (short string), 'value_perception' (short string)\n"
            "- content_strategy (dict): 'content_types' (list of 3 items), 'frequency' (short string), 'quality_score' (short string), 'engagement_level' (short string)\n"
            "- improvement_suggestions (list[dict]): Exactly 3 items with 'suggestion', 'priority', 'expected_impact'\n"
            "- competitive_advantages (list[str]): Exactly 3 short strings\n"
            "- market_opportunities (list[str]): Exactly 3 short strings\n"
            "Be strategic and extremely concise."
        )
        user_prompt = f"Analyze this competitor:\n{competitor_info}"
        return self._call(system_prompt, user_prompt)

    # ── 8. Brand voice analysis ─────────────────────────────────────

    def analyze_brand_voice(self, brand_text: str) -> Dict[str, Any]:
        """Analyse a block of brand copy to extract voice characteristics.

        Returns keys: brand_tone, writing_style, vocabulary, consistency_score,
        suggestions, voice_attributes, dos_and_donts.
        """
        system_prompt = (
            "You are a brand strategist and linguist.  Analyse the supplied "
            "text and return JSON with keys:\n"
            "- brand_tone (dict): 'primary_tone', 'secondary_tones' (list), 'emotional_range'\n"
            "- writing_style (dict): 'sentence_structure', 'complexity_level', 'formality', 'pacing'\n"
            "- vocabulary (dict): 'power_words' (list), 'avoided_words' (list), 'jargon_level', 'reading_level'\n"
            "- consistency_score (dict): 'overall_score' (0-100), 'tone_consistency', 'style_consistency', 'areas_of_inconsistency'\n"
            "- suggestions (list[dict]): Improvements with 'area', 'current_state', 'recommendation', 'priority'\n"
            "- voice_attributes (list[str]): 5-7 adjectives that define this voice\n"
            "- dos_and_donts (dict): 'dos' (list), 'donts' (list) for brand guidelines\n"
            "Be precise and cite examples from the text."
        )
        user_prompt = f"Analyze the brand voice in this text:\n\n{brand_text}"
        return self._call(system_prompt, user_prompt)

    # ── 9. Landing page content ─────────────────────────────────────

    def generate_landing_page(
        self,
        product: str,
        audience: str,
        usp: str,
    ) -> Dict[str, Any]:
        """Generate full landing-page content.

        Returns keys: hero_section, features, benefits, testimonials,
        pricing, cta_sections, faqs, seo_content, social_proof.
        """
        system_prompt = (
            "You are a conversion-rate optimisation expert and copywriter.  "
            "Create landing-page content in JSON with keys:\n"
            "- hero_section (dict): 'headline', 'subheadline', 'cta_text', 'cta_color', 'hero_image_description'\n"
            "- features (list[dict]): 4-6 features each with 'title', 'description', 'icon_suggestion'\n"
            "- benefits (list[dict]): 4-6 benefits each with 'title', 'description', 'proof_point'\n"
            "- testimonials (list[dict]): 3 sample testimonials with 'name', 'role', 'company', 'quote', 'rating'\n"
            "- pricing (list[dict]): 2-3 tiers with 'name', 'price', 'period', 'features' (list), 'is_popular' (bool)\n"
            "- cta_sections (list[dict]): 3 CTA blocks with 'headline', 'description', 'button_text'\n"
            "- faqs (list[dict]): 6-8 FAQs with 'question', 'answer'\n"
            "- seo_content (dict): 'title', 'meta_description', 'og_title', 'og_description'\n"
            "- social_proof (dict): 'stats' (list of 'metric' + 'value'), 'logos_description', 'trust_badges'\n"
            "Write conversion-focused, benefit-led copy."
        )
        user_prompt = (
            f"Create landing page content for:\n"
            f"Product: {product}\nTarget Audience: {audience}\n"
            f"Unique Selling Proposition: {usp}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 10. Funnel analysis ─────────────────────────────────────────

    def analyze_funnel(self, funnel_data: str) -> Dict[str, Any]:
        """Analyze a marketing/sales funnel.

        Returns keys: tofu_analysis, mofu_analysis, bofu_analysis,
        leak_points, improvement_ideas, conversion_suggestions,
        benchmark_comparison, priority_actions.
        """
        system_prompt = (
            "You are a funnel-optimisation specialist.  Analyse the "
            "provided funnel data and return JSON with keys:\n"
            "- tofu_analysis (dict): 'current_performance', 'traffic_sources', 'content_effectiveness', 'recommendations'\n"
            "- mofu_analysis (dict): 'engagement_rate', 'lead_quality', 'nurturing_effectiveness', 'recommendations'\n"
            "- bofu_analysis (dict): 'conversion_rate', 'sales_cycle', 'objection_handling', 'recommendations'\n"
            "- leak_points (list[dict]): Each with 'stage', 'description', 'estimated_loss', 'fix_priority'\n"
            "- improvement_ideas (list[dict]): Each with 'idea', 'stage', 'expected_impact', 'effort_level', 'timeline'\n"
            "- conversion_suggestions (list[dict]): Each with 'tactic', 'expected_lift', 'implementation_steps'\n"
            "- benchmark_comparison (dict): Industry benchmarks vs current performance\n"
            "- priority_actions (list[dict]): Top 5 actions ordered by impact, with 'action', 'why', 'how'\n"
            "Use data-informed reasoning."
        )
        user_prompt = f"Analyze this marketing funnel:\n{funnel_data}"
        return self._call(system_prompt, user_prompt)

    # ── 11. Lead scoring ────────────────────────────────────────────

    def score_lead(self, lead_info: str) -> Dict[str, Any]:
        """Score a lead on a 0-100 scale with reasoning.

        Returns keys: score, status, probability, priority,
        reasoning, next_actions, qualification_details.
        """
        system_prompt = (
            "You are a lead-scoring AI.  Evaluate the lead and return JSON "
            "with keys:\n"
            "- score (int): 0–100 lead score\n"
            "- status (str): 'cold', 'warm', or 'hot'\n"
            "- probability (float): 0.0–1.0 conversion probability\n"
            "- priority (str): 'low', 'medium', 'high', 'urgent'\n"
            "- reasoning (str): Detailed paragraph explaining the score\n"
            "- next_actions (list[str]): 3-5 recommended follow-up actions\n"
            "- qualification_details (dict): 'budget_fit', 'authority', 'need', 'timeline' (BANT)\n"
            "Be precise and justify the score with evidence from the data."
        )
        user_prompt = f"Score this lead:\n{lead_info}"
        return self._call(system_prompt, user_prompt, temperature=0.3)

    # ── 12. Chat completion ─────────────────────────────────────────

    def chat_completion(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> str:
        """General-purpose chat completion for the AI assistant.

        Unlike other methods this returns plain text (not JSON).

        Args:
            messages:      List of ``{"role": ..., "content": ...}`` dicts.
            system_prompt: Optional system instruction prepended to the
                           conversation.

        Returns:
            The assistant's reply as a string.
        """
        if self.client is None:
            raise RuntimeError(
                "Groq client is not initialised. Set GROQ_API_KEY."
            )

        all_messages: List[Dict[str, str]] = []
        if system_prompt:
            all_messages.append({"role": "system", "content": system_prompt})
        else:
            all_messages.append({
                "role": "system",
                "content": (
                    "You are GrowthPilot AI — an expert growth-marketing "
                    "assistant.  Provide actionable, data-driven advice on "
                    "campaigns, content, SEO, analytics, lead generation, "
                    "and brand strategy.  Be concise but thorough.  Use "
                    "Markdown formatting for readability."
                ),
            })
        all_messages.extend(messages)

        try:
            response = self.client.chat.completions.create(
                model=settings.GROQ_PRIMARY_MODEL,
                messages=all_messages,
                temperature=settings.GROQ_TEMPERATURE,
                max_tokens=settings.GROQ_MAX_TOKENS,
            )
            return response.choices[0].message.content
        except Exception as exc:
            logger.error("Chat completion failed: %s", exc)
            return f"I'm sorry, I encountered an error: {exc}"

    # ── 13. Report generation ───────────────────────────────────────

    def generate_report(
        self,
        report_type: str,
        data: str,
    ) -> Dict[str, Any]:
        """Generate a structured marketing report.

        Returns keys: executive_summary, key_metrics, growth_suggestions,
        performance_analysis, trends, recommendations, action_items.
        """
        system_prompt = (
            "You are a marketing analytics director.  Generate a professional "
            f"{report_type} report in JSON with keys:\n"
            "- executive_summary (str): 3-5 sentence executive summary\n"
            "- key_metrics (list[dict]): Each with 'metric', 'value', 'change', 'trend'\n"
            "- growth_suggestions (list[dict]): Each with 'area', 'suggestion', 'expected_impact', 'priority'\n"
            "- performance_analysis (dict): 'overall_grade' (A-F), 'strengths', 'weaknesses', 'highlights'\n"
            "- trends (list[dict]): Each with 'trend', 'direction', 'significance'\n"
            "- recommendations (list[str]): Top 5 recommendations\n"
            "- action_items (list[dict]): Each with 'task', 'owner', 'deadline', 'priority'\n"
            "Use the data provided to back every claim."
        )
        user_prompt = f"Generate a {report_type} report from this data:\n{data}"
        return self._call(system_prompt, user_prompt)

    # ── 14. Recommendations ─────────────────────────────────────────

    def generate_recommendations(
        self,
        user_data: str,
    ) -> Dict[str, Any]:
        """Generate personalised marketing recommendations.

        Returns keys: best_campaign, audience_recommendation,
        platform_recommendation, content_recommendations,
        posting_time, budget_allocation, growth_hacks.
        """
        system_prompt = (
            "You are a growth-hacking advisor.  Based on the user's data, "
            "provide personalised recommendations in JSON with keys:\n"
            "- best_campaign (dict): 'type', 'description', 'expected_roi', 'timeline'\n"
            "- audience_recommendation (dict): 'primary_segment', 'secondary_segment', 'untapped_segments'\n"
            "- platform_recommendation (list[dict]): Ranked platforms with 'platform', 'reason', 'strategy'\n"
            "- content_recommendations (list[dict]): Content ideas with 'type', 'topic', 'format', 'frequency'\n"
            "- posting_time (dict): 'best_days' (list), 'best_hours' (list), 'timezone', 'frequency'\n"
            "- budget_allocation (list[dict]): 'channel', 'percentage', 'expected_return'\n"
            "- growth_hacks (list[dict]): 5 quick wins with 'hack', 'effort', 'impact'\n"
            "Be specific and actionable."
        )
        user_prompt = (
            f"Provide personalised marketing recommendations based on:\n{user_data}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 15. Trend analysis ──────────────────────────────────────────

    def analyze_trends(
        self,
        industry: str,
        keywords: str,
    ) -> Dict[str, Any]:
        """Analyse industry trends and emerging opportunities.

        Returns keys: trending_topics, upcoming_opportunities,
        social_trends, content_opportunities, seasonal_trends,
        competitor_moves, technology_trends.
        """
        system_prompt = (
            "You are a trend-analysis AI.  Identify current and emerging "
            "trends for the given industry.  Return JSON with keys:\n"
            "- trending_topics (list[dict]): Each with 'topic', 'momentum' (rising/stable/declining), 'relevance_score' (1-10), 'description'\n"
            "- upcoming_opportunities (list[dict]): Each with 'opportunity', 'timeline', 'potential_impact', 'action_required'\n"
            "- social_trends (list[dict]): Each with 'platform', 'trend', 'engagement_level', 'recommendation'\n"
            "- content_opportunities (list[dict]): Each with 'topic', 'format', 'target_keyword', 'competition_level'\n"
            "- seasonal_trends (list[dict]): Each with 'period', 'trend', 'preparation_needed'\n"
            "- competitor_moves (list[str]): Notable strategic shifts in the space\n"
            "- technology_trends (list[dict]): Each with 'technology', 'adoption_stage', 'relevance'\n"
            "Ground your analysis in plausible real-world signals."
        )
        user_prompt = (
            f"Analyze marketing trends for:\n"
            f"Industry: {industry}\nKeywords: {keywords}"
        )
        return self._call(system_prompt, user_prompt)

    # ── 16. Content calendar ────────────────────────────────────────

    def generate_content_calendar(
        self,
        topic: str,
        duration: str,
        platforms: str,
    ) -> Dict[str, Any]:
        """Generate a structured content calendar.

        Returns keys: calendar, content_themes, content_mix,
        repurposing_plan, kpi_targets.
        """
        system_prompt = (
            "You are a content-planning strategist.  Create a detailed content "
            "calendar in JSON with keys:\n"
            "- calendar (list[dict]): Each entry with 'date' (YYYY-MM-DD), 'day_of_week', "
            "'platform', 'content_type', 'topic', 'caption_preview', 'hashtags', "
            "'time_to_post', 'objective', 'status'\n"
            "- content_themes (list[dict]): Weekly themes with 'week', 'theme', 'rationale'\n"
            "- content_mix (dict): Percentage breakdown of 'educational', 'promotional', "
            "'entertaining', 'user_generated', 'behind_the_scenes'\n"
            "- repurposing_plan (list[dict]): How to repurpose content across platforms with "
            "'original_format', 'repurposed_format', 'platform', 'modifications'\n"
            "- kpi_targets (list[dict]): Each with 'metric', 'target', 'measurement_method'\n"
            "Ensure variety in content types and maintain a consistent posting rhythm."
        )
        user_prompt = (
            f"Create a content calendar for:\n"
            f"Topic/Niche: {topic}\nDuration: {duration}\n"
            f"Platforms: {platforms}"
        )
        return self._call(system_prompt, user_prompt)


# ── Module-level singleton ──────────────────────────────────────────
groq_service = GroqService()
