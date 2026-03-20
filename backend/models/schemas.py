"""
Pydantic схемы для API
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


# === Запросы ===

class TextAnalysisRequest(BaseModel):
    """Запрос на анализ текста"""
    text: str = Field(..., min_length=10, description="Текст для анализа")
    reference_ids: List[str] = Field(default_factory=list, description="ID референсов для сравнения")


class ImageAnalysisRequest(BaseModel):
    """Запрос на анализ изображения"""
    image_base64: str = Field(..., description="Изображение в base64")
    mime_type: str = Field(default="image/jpeg", description="MIME тип изображения")
    reference_ids: List[str] = Field(default_factory=list, description="ID референсов для сравнения")


class ParseDemoRequest(BaseModel):
    """Запрос на парсинг URL"""
    url: str = Field(..., description="URL для парсинга")
    reference_ids: List[str] = Field(default_factory=list, description="ID референсов для сравнения")


# === Ответы ===

class CompetitorAnalysis(BaseModel):
    """Структурированный анализ конкурента"""
    strengths: List[str] = Field(default_factory=list, description="Сильные стороны")
    weaknesses: List[str] = Field(default_factory=list, description="Слабые стороны")
    unique_offers: List[str] = Field(default_factory=list, description="Уникальные предложения")
    recommendations: List[str] = Field(default_factory=list, description="Рекомендации")
    summary: str = Field("", description="Общее резюме")
    comparison_score: Optional[int] = Field(None, ge=-5, le=5, description="Сравнительный скоринг (-5 до +5)")
    comparison_description: Optional[str] = Field("", description="Описание сравнения с референсом")


class ImageAnalysis(BaseModel):
    """Анализ изображения"""
    description: str = Field("", description="Описание изображения")
    marketing_insights: List[str] = Field(default_factory=list, description="Маркетинговые инсайты")
    visual_style_score: int = Field(0, ge=0, le=10, description="Оценка визуального стиля (0-10)")
    visual_style_analysis: str = Field("", description="Анализ визуального стиля")
    recommendations: List[str] = Field(default_factory=list, description="Рекомендации")
    comparison_score: Optional[int] = Field(None, ge=-5, le=5, description="Сравнительный скоринг (-5 до +5)")
    comparison_description: Optional[str] = Field("", description="Описание сравнения с референсом")


class ParsedContent(BaseModel):
    """Результат парсинга страницы"""
    url: str
    title: Optional[str] = None
    h1: Optional[str] = None
    first_paragraph: Optional[str] = None
    analysis: Optional[CompetitorAnalysis] = None
    error: Optional[str] = None


class TextAnalysisResponse(BaseModel):
    """Ответ на анализ текста"""
    success: bool
    analysis: Optional[CompetitorAnalysis] = None
    error: Optional[str] = None


class ImageAnalysisResponse(BaseModel):
    """Ответ на анализ изображения"""
    success: bool
    analysis: Optional[ImageAnalysis] = None
    error: Optional[str] = None


class ParseDemoResponse(BaseModel):
    """Ответ на парсинг"""
    success: bool
    data: Optional[ParsedContent] = None
    error: Optional[str] = None


# === История ===

class HistoryItem(BaseModel):
    """Элемент истории"""
    id: str
    timestamp: datetime
    request_type: str  # "text", "image", "parse"
    request_summary: str
    response_summary: str
    full_request: Optional[str] = None  # Полный текст/URL запроса
    full_response: Optional[dict] = None  # Полный ответ анализа


class HistoryResponse(BaseModel):
    """Ответ со списком истории"""
    items: List[HistoryItem]
    total: int


# === Референсы ===

class ReferenceType(str):
    """Тип референса"""
    TEXT = "text"
    IMAGE = "image"
    WEBSITE = "website"


class ReferenceItem(BaseModel):
    """Элемент референса"""
    id: str
    name: str
    reference_type: str  # "text", "image", "website"
    content: Optional[str] = None  # Текстовое содержимое или base64 для изображения
    url: Optional[str] = None  # URL для website референса
    created_at: datetime


class TextReferenceAdd(BaseModel):
    """Запрос на добавление текстового референса"""
    name: str = Field(..., min_length=1, max_length=100, description="Название референса")
    content: str = Field(..., min_length=10, description="Текстовое содержимое")


class ImageReferenceAdd(BaseModel):
    """Запрос на добавление референса-изображения"""
    name: str = Field(..., min_length=1, max_length=100, description="Название референса")
    image_base64: str = Field(..., description="Изображение в base64")


class WebsiteReferenceAdd(BaseModel):
    """Запрос на добавление website референса"""
    name: str = Field(..., min_length=1, max_length=100, description="Название референса")
    url: str = Field(..., description="URL сайта")


class ReferencesResponse(BaseModel):
    """Ответ со списком референсов"""
    items: List[ReferenceItem]
    total: int

