"""
API клиент для связи с backend
"""
import requests
from typing import Optional, Dict, Any
import base64


class APIClient:
    """Клиент для работы с API backend"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.timeout = 120  # 2 минуты для долгих операций
    
    def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Выполнить HTTP запрос"""
        url = f"{self.base_url}{endpoint}"
        kwargs.setdefault('timeout', self.timeout)
        
        try:
            response = requests.request(method, url, **kwargs)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            return {"success": False, "error": "Не удалось подключиться к серверу. Убедитесь, что backend запущен."}
        except requests.exceptions.Timeout:
            return {"success": False, "error": "Превышено время ожидания ответа от сервера."}
        except requests.exceptions.HTTPError as e:
            return {"success": False, "error": f"HTTP ошибка: {e}"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def check_health(self) -> bool:
        """Проверить доступность сервера"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def analyze_text(self, text: str, reference_ids: list = None) -> Dict[str, Any]:
        """Анализ текста конкурента"""
        return self._request(
            "POST",
            "/analyze_text",
            json={"text": text, "reference_ids": reference_ids or []}
        )
    
    def analyze_image(self, image_path: str, reference_ids: list = None) -> Dict[str, Any]:
        """Анализ изображения конкурента"""
        try:
            with open(image_path, 'rb') as f:
                image_data = f.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')
                return self._request(
                    "POST",
                    "/analyze_image",
                    json={"image_base64": image_base64, "mime_type": "image/jpeg", "reference_ids": reference_ids or []}
                )
        except FileNotFoundError:
            return {"success": False, "error": "Файл не найден"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def analyze_image_bytes(self, image_bytes: bytes, filename: str = "image.jpg", reference_ids: list = None) -> Dict[str, Any]:
        """Анализ изображения из bytes"""
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        return self._request(
            "POST",
            "/analyze_image",
            json={"image_base64": image_base64, "mime_type": "image/jpeg", "reference_ids": reference_ids or []}
        )
    
    def parse_demo(self, url: str, reference_ids: list = None) -> Dict[str, Any]:
        """Парсинг и анализ сайта"""
        return self._request(
            "POST",
            "/parse_demo",
            json={"url": url, "reference_ids": reference_ids or []}
        )
    
    def get_history(self) -> Dict[str, Any]:
        """Получить историю запросов"""
        return self._request("GET", "/history")
    
    def clear_history(self) -> Dict[str, Any]:
        """Очистить историю"""
        return self._request("DELETE", "/history")
    
    # === Референсы ===
    
    def get_references(self) -> Dict[str, Any]:
        """Получить все референсы"""
        return self._request("GET", "/references")
    
    def add_text_reference(self, name: str, content: str) -> Dict[str, Any]:
        """Добавить текстовый референс"""
        return self._request(
            "POST",
            "/references/text",
            json={"name": name, "content": content}
        )
    
    def add_image_reference(self, name: str, image_path: str) -> Dict[str, Any]:
        """Добавить референс-изображение"""
        try:
            with open(image_path, 'rb') as f:
                image_data = f.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')
                return self._request(
                    "POST",
                    "/references/image",
                    json={"name": name, "image_base64": image_base64}
                )
        except FileNotFoundError:
            return {"success": False, "error": "Файл не найден"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def add_website_reference(self, name: str, url: str) -> Dict[str, Any]:
        """Добавить website референс"""
        return self._request(
            "POST",
            "/references/website",
            json={"name": name, "url": url}
        )
    
    def delete_reference(self, ref_id: str) -> Dict[str, Any]:
        """Удалить референс"""
        return self._request("DELETE", f"/references/{ref_id}")


# Глобальный экземпляр
api_client = APIClient()

