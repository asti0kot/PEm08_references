"""
Сервис для работы с OpenAI API
"""
import base64
import json
import re
import time
import logging
from typing import Optional, List

from openai import OpenAI

from backend.config import settings
from backend.models.schemas import CompetitorAnalysis, ImageAnalysis
from backend.services.references_service import references_service

# Логгер для сервиса
logger = logging.getLogger("competitor_monitor.openai")


class OpenAIService:
    """Сервис для анализа через OpenAI API"""
    
    def __init__(self):
        logger.info("=" * 50)
        logger.info("Инициализация OpenAI сервиса")
        logger.info(f"  Модель текста: {settings.openai_model}")
        logger.info(f"  Модель vision: {settings.openai_vision_model}")
        logger.info(f"  API ключ: {'*' * 10}...{settings.openai_api_key[-4:] if settings.openai_api_key else 'НЕ ЗАДАН'}")
        
        self.client = OpenAI(
            api_key=settings.openai_api_key
        )
        self.model = settings.openai_model
        self.vision_model = settings.openai_vision_model
        
        logger.info("OpenAI сервис инициализирован успешно ✓")
        logger.info("=" * 50)
    
    def _get_references_context(self, reference_ids: List[str]) -> str:
        """Получить контекст из референсов для промпта"""
        if not reference_ids:
            return ""
        
        refs = references_service.get_references_by_ids(reference_ids)
        if not refs:
            return ""
        
        context_parts = ["=== REFERENCE MATERIALS (for comparison) ==="]
        
        for ref in refs:
            if ref.reference_type == "text" and ref.content:
                context_parts.append(f"\n[TEXT REFERENCE: {ref.name}]\n{ref.content[:1500]}")
            elif ref.reference_type == "image" and ref.content:
                context_parts.append(f"\n[IMAGE REFERENCE: {ref.name}] (image data available)")
            elif ref.reference_type == "website" and ref.url:
                context_parts.append(f"\n[WEBSITE REFERENCE: {ref.name}]\nURL: {ref.url}")
        
        context_parts.append("\n=== END REFERENCES ===\n")
        return "\n".join(context_parts)
    
    def _parse_json_response(self, content: str) -> dict:
        """Извлечь JSON из ответа модели"""
        if not content:
            return {}
        logger.debug(f"Парсинг JSON ответа, длина: {len(content)} символов")
        
        # Пробуем найти JSON в markdown блоке
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', content)
        if json_match:
            content = json_match.group(1)
            logger.debug("JSON найден в markdown блоке")
        
        # Пробуем найти JSON объект
        json_match = re.search(r'\{[\s\S]*\}', content)
        if json_match:
            content = json_match.group(0)
            logger.debug("JSON объект извлечён")
        
        try:
            result = json.loads(content)
            logger.debug(f"JSON успешно распарсен, ключей: {len(result)}")
            return result
        except json.JSONDecodeError as e:
            logger.warning(f"Ошибка парсинга JSON: {e}")
            logger.debug(f"Проблемный контент: {content[:200]}...")
            return {}
    
    async def analyze_text(self, text: str, reference_ids: List[str] = None) -> CompetitorAnalysis:
        """Анализ текста конкурента"""
        reference_ids = reference_ids or []
        
        logger.info("=" * 50)
        logger.info("ANALYSIS OF COMPETITOR TEXT")
        logger.info(f"  Text length: {len(text)} chars")
        logger.info(f"  Preview: {text[:100]}...")
        logger.info(f"  Model: {self.model}")
        logger.info(f"  References: {len(reference_ids)}")
        
        # Get references context
        refs_context = self._get_references_context(reference_ids)
        
        base_prompt = '''You are an expert in competitive analysis. Analyze the competitor's text and return structured JSON response.

Format (strict JSON):
{
    "strengths": ["strong side 1", "strong side 2", ...],
    "weaknesses": ["weak side 1", "weak side 2", ...],
    "unique_offers": ["unique offer 1", "unique offer 2", ...],
    "recommendations": ["recommendation 1", "recommendation 2", ...],
    "summary": "Brief analysis summary",
    "comparison_score": null,
    "comparison_description": "Comparison description"
}

Important:
- Each array should contain 3-5 items
- Write in Russian
- Be specific and practical in recommendations'''
        
        if refs_context:
            comparison_prompt = '''
IMPORTANT - Compare with reference materials:
''' + refs_context + '''
When analyzing, compare this competitor against the reference materials provided above.
Identify what is similar, different, better, or worse compared to your references.

ADDITIONAL REQUIREMENTS:
1. comparison_score: integer from -5 to +5 (step 1):
   - -5: analyzed object is MUCH WORSE than reference
   - -4: analyzed object is significantly worse
   - -3: analyzed object is moderately worse
   - -2: analyzed object is slightly worse
   - -1: analyzed object is marginally worse
   - 0: analyzed object is approximately equal to reference
   - +1: analyzed object is marginally better
   - +2: analyzed object is slightly better
   - +3: analyzed object is moderately better
   - +4: analyzed object is significantly better
   - +5: analyzed object is MUCH BETTER than reference

2. comparison_description: detailed text (50-200 words) explaining:
   - What aspects are better/worse compared to reference
   - Specific differences in features, quality, design, pricing, etc.
   - What can be learned from reference (if reference is better)
   - What reference can learn from analyzed object (if analyzed is better)
   Write in Russian.'''
            system_prompt = base_prompt + comparison_prompt
        else:
            system_prompt = base_prompt

        start_time = time.time()
        logger.info("  Отправка запроса к API...")
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Проанализируй текст конкурента:\n\n{text}"}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            elapsed = time.time() - start_time
            logger.info(f"  ✓ Ответ получен за {elapsed:.2f} сек")
            
            content = response.choices[0].message.content
            logger.info(f"  Длина ответа: {len(content)} символов")
            logger.debug(f"  Использовано токенов: {response.usage.total_tokens if response.usage else 'N/A'}")
            
            data = self._parse_json_response(content)
            
            result = CompetitorAnalysis(
                strengths=data.get("strengths", []),
                weaknesses=data.get("weaknesses", []),
                unique_offers=data.get("unique_offers", []),
                recommendations=data.get("recommendations", []),
                summary=data.get("summary", ""),
                comparison_score=data.get("comparison_score"),
                comparison_description=data.get("comparison_description", "")
            )
            
            logger.info(f"  Result: {len(result.strengths)} strengths, {len(result.weaknesses)} weaknesses")
            if result.comparison_score is not None:
                logger.info(f"  Comparison score: {result.comparison_score}")
            logger.info("=" * 50)
            
            return result
            
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"  ✗ Ошибка API за {elapsed:.2f} сек: {e}")
            logger.error("=" * 50)
            raise
    
    async def analyze_image(self, image_base64: str, mime_type: str = "image/jpeg", reference_ids: List[str] = None) -> ImageAnalysis:
        """Анализ изображения (баннер, сайт, упаковка)"""
        reference_ids = reference_ids or []
        
        logger.info("=" * 50)
        logger.info("ANALYSIS OF IMAGE")
        logger.info(f"  Base64 size: {len(image_base64)} chars")
        logger.info(f"  MIME type: {mime_type}")
        logger.info(f"  Model: {self.vision_model}")
        logger.info(f"  References: {len(reference_ids)}")
        
        refs_context = self._get_references_context(reference_ids)
        
        base_prompt = '''You are an expert in visual marketing and design. Analyze the competitor image (banner, website, product packaging, etc.) and return structured JSON response.

Format (strict JSON):
{
    "description": "Detailed description of what is depicted",
    "marketing_insights": ["insight 1", "insight 2", ...],
    "visual_style_score": 7,
    "visual_style_analysis": "Analysis of competitor visual style",
    "recommendations": ["recommendation 1", "recommendation 2", ...],
    "comparison_score": null,
    "comparison_description": "Comparison description"
}

Important:
- visual_style_score from 0 to 10
- Each array should contain 3-5 items
- Write in Russian
- Evaluate: color palette, typography, composition, UX/UI elements'''
        
        if refs_context:
            comparison_prompt = '''
IMPORTANT - Compare with reference materials:
''' + refs_context + '''
When analyzing, compare this image against the reference materials provided above.
Identify what is similar, different, better, or worse compared to your references.

ADDITIONAL REQUIREMENTS:
1. comparison_score: integer from -5 to +5 (step 1):
   - -5: analyzed object is MUCH WORSE than reference
   - -4: analyzed object is significantly worse
   - -3: analyzed object is moderately worse
   - -2: analyzed object is slightly worse
   - -1: analyzed object is marginally worse
   - 0: analyzed object is approximately equal to reference
   - +1: analyzed object is marginally better
   - +2: analyzed object is slightly better
   - +3: analyzed object is moderately better
   - +4: analyzed object is significantly better
   - +5: analyzed object is MUCH BETTER than reference

2. comparison_description: detailed text (50-200 words) explaining:
   - What aspects are better/worse compared to reference
   - Specific differences in visual design, colors, layout, typography
   - What can be learned from reference (if reference is better)
   - What reference can learn from analyzed object (if analyzed is better)
   Write in Russian.'''
            system_prompt = base_prompt + comparison_prompt
        else:
            system_prompt = base_prompt

        start_time = time.time()
        logger.info("  Отправка запроса к Vision API...")
        
        try:
            response = self.client.chat.completions.create(
                model=self.vision_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": "Проанализируй это изображение конкурента с точки зрения маркетинга и дизайна:"
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{mime_type};base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.7,
                max_tokens=2000
            )
            
            elapsed = time.time() - start_time
            logger.info(f"  ✓ Ответ получен за {elapsed:.2f} сек")
            
            content = response.choices[0].message.content
            logger.info(f"  Длина ответа: {len(content)} символов")
            
            data = self._parse_json_response(content)
            
            result = ImageAnalysis(
                description=data.get("description", ""),
                marketing_insights=data.get("marketing_insights", []),
                visual_style_score=data.get("visual_style_score", 5),
                visual_style_analysis=data.get("visual_style_analysis", ""),
                recommendations=data.get("recommendations", []),
                comparison_score=data.get("comparison_score"),
                comparison_description=data.get("comparison_description", "")
            )
            
            logger.info(f"  Result: style score {result.visual_style_score}/10")
            if result.comparison_score is not None:
                logger.info(f"  Comparison score: {result.comparison_score}")
            logger.info("=" * 50)
            
            return result
            
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"  ✗ Ошибка Vision API за {elapsed:.2f} сек: {e}")
            logger.error("=" * 50)
            raise
    
    async def analyze_parsed_content(
        self, 
        title: Optional[str], 
        h1: Optional[str], 
        paragraph: Optional[str],
        reference_ids: List[str] = None
    ) -> CompetitorAnalysis:
        """Анализ распарсенного контента сайта"""
        reference_ids = reference_ids or []
        
        logger.info("ANALYSIS OF PARSED CONTENT")
        logger.info(f"  Title: {title[:50] if title else 'N/A'}...")
        logger.info(f"  H1: {h1[:50] if h1 else 'N/A'}...")
        logger.info(f"  Paragraph: {paragraph[:50] if paragraph else 'N/A'}...")
        
        content_parts = []
        if title:
            content_parts.append(f"Title: {title}")
        if h1:
            content_parts.append(f"H1: {h1}")
        if paragraph:
            content_parts.append(f"First paragraph: {paragraph}")
        
        combined_text = "\n\n".join(content_parts)
        
        if not combined_text.strip():
            logger.warning("  Empty content, returning empty analysis")
            return CompetitorAnalysis(
                summary="Ne udalos izvlech kontent dlya analiza"
            )
        
        return await self.analyze_text(combined_text, reference_ids)
    
    async def analyze_website_screenshot(
        self,
        screenshot_base64: str,
        url: str,
        title: Optional[str] = None,
        h1: Optional[str] = None,
        first_paragraph: Optional[str] = None,
        reference_ids: List[str] = None
    ) -> CompetitorAnalysis:
        """Комплексный анализ сайта конкурента по скриншоту"""
        reference_ids = reference_ids or []
        
        logger.info("=" * 50)
        logger.info("COMPLEX ANALYSIS OF WEBSITE")
        logger.info(f"  URL: {url}")
        logger.info(f"  Title: {title[:50] if title else 'N/A'}...")
        logger.info(f"  H1: {h1[:50] if h1 else 'N/A'}...")
        logger.info(f"  Screenshot size: {len(screenshot_base64)} chars")
        logger.info(f"  Model: {self.vision_model}")
        logger.info(f"  References: {len(reference_ids)}")
        
        # Get references context
        refs_context = self._get_references_context(reference_ids)
        
        # Form context from extracted data
        context_parts = [f"URL: {url}"]
        if title:
            context_parts.append(f"Title: {title}")
        if h1:
            context_parts.append(f"H1: {h1}")
        if first_paragraph:
            context_parts.append(f"Page text: {first_paragraph[:300]}")
        
        context = "\n".join(context_parts)
        logger.debug(f"  Context:\n{context}")
        
        base_prompt = '''You are an expert in competitive analysis and UX/UI design. Analyze the competitor website screenshot and return structured JSON response.

Format (strict JSON):
{
    "strengths": ["strong side 1", "strong side 2", ...],
    "weaknesses": ["weak side 1", "weak side 2", ...],
    "unique_offers": ["unique offer/feature 1", "unique offer/feature 2", ...],
    "recommendations": ["recommendation 1", "recommendation 2", ...],
    "summary": "Complex summary of competitor website analysis",
    "comparison_score": null,
    "comparison_description": "Comparison description"
}

When analyzing pay attention to:
- Design and visual style (colors, fonts, composition)
- UX/UI: navigation, element placement, CTA buttons
- Content: headings, texts, calls to action
- Unique selling propositions (USP)
- Target audience (who the site is aimed at)
- Technological and design modernity

Important:
- Each array should contain 4-6 specific items
- Write in Russian
- Be specific and practical
- Give actionable recommendations'''
        
        if refs_context:
            comparison_prompt = '''
IMPORTANT - Compare with reference materials:
''' + refs_context + '''
When analyzing, compare this website against the reference materials provided above.
Identify what is similar, different, better, or worse compared to your references.

ADDITIONAL REQUIREMENTS:
1. comparison_score: integer from -5 to +5 (step 1):
   - -5: analyzed website is MUCH WORSE than reference
   - -4: analyzed website is significantly worse
   - -3: analyzed website is moderately worse
   - -2: analyzed website is slightly worse
   - -1: analyzed website is marginally worse
   - 0: analyzed website is approximately equal to reference
   - +1: analyzed website is marginally better
   - +2: analyzed website is slightly better
   - +3: analyzed website is moderately better
   - +4: analyzed website is significantly better
   - +5: analyzed website is MUCH BETTER than reference

2. comparison_description: detailed text (50-200 words) explaining:
   - What aspects are better/worse compared to reference
   - Specific differences in design, UX, content, features, pricing
   - What can be learned from reference (if reference is better)
   - What reference can learn from analyzed website (if analyzed is better)
   Write in Russian.'''
            system_prompt = base_prompt + comparison_prompt
        else:
            system_prompt = base_prompt

        start_time = time.time()
        logger.info("  Отправка скриншота в Vision API...")
        
        try:
            response = self.client.chat.completions.create(
                model=self.vision_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": f"Проведи комплексный конкурентный анализ этого сайта:\n\n{context}"
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{screenshot_base64}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.7,
                max_tokens=3000
            )
            
            elapsed = time.time() - start_time
            logger.info(f"  ✓ Ответ получен за {elapsed:.2f} сек")
            
            content = response.choices[0].message.content
            logger.info(f"  Длина ответа: {len(content)} символов")
            
            data = self._parse_json_response(content)
            
            result = CompetitorAnalysis(
                strengths=data.get("strengths", []),
                weaknesses=data.get("weaknesses", []),
                unique_offers=data.get("unique_offers", []),
                recommendations=data.get("recommendations", []),
                summary=data.get("summary", ""),
                comparison_score=data.get("comparison_score"),
                comparison_description=data.get("comparison_description", "")
            )
            
            logger.info(f"  Result:")
            logger.info(f"    - Strengths: {len(result.strengths)}")
            logger.info(f"    - Weaknesses: {len(result.weaknesses)}")
            if result.comparison_score is not None:
                logger.info(f"    - Comparison score: {result.comparison_score}")
            logger.info("=" * 50)
            
            return result
            
        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"  ✗ Ошибка Vision API за {elapsed:.2f} сек: {e}")
            logger.error("=" * 50)
            raise


# Глобальный экземпляр
logger.info("Создание глобального экземпляра OpenAI сервиса...")
openai_service = OpenAIService()
