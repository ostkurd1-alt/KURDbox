
# -*- coding: utf-8 -*-
"""
KURDOST Unified API Key Orchestrator
نظام إدارة وتوجيه ذكي لمفاتيح واجهات برمجة التطبيقات (API)
يقوم بتوزيع الطلبات على أفضل مزود حسب الأداء والجاهزية
"""

import json
import logging
import os
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
import yaml

from kurdost_smart_routing import SmartRoutingEngine, ProviderStatus

# إعداد السجلات
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# مسارات الملفات
CONFIG_PATH = Path("C:/Users/kozer/.continue/config.yaml")
APP_DIR = CONFIG_PATH.parent
METRICS_FILE = APP_DIR / "kurdost_metrics.json"
AUDIT_LOG_PATH = APP_DIR / "kurdost_audit.log"


class APIRequest:
    """تمثيل طلب API"""
    def __init__(self, endpoint: str, method: str = "POST", 
                 headers: Optional[Dict[str, str]] = None,
                 params: Optional[Dict[str, Any]] = None,
                 body: Optional[Dict[str, Any]] = None,
                 timeout: int = 30):
        self.endpoint = endpoint
        self.method = method
        self.headers = headers or {}
        self.params = params or {}
        self.body = body or {}
        self.timeout = timeout
        self.timestamp = datetime.now()


class APIResponse:
    """تمثيل استجابة API"""
    def __init__(self, success: bool, data: Any = None, 
                 error: Optional[str] = None, 
                 provider: Optional[str] = None,
                 latency: float = 0.0):
        self.success = success
        self.data = data
        self.error = error
        self.provider = provider
        self.latency = latency
        self.timestamp = datetime.now()


class KURDOSTOrchestrator:
    """الفئة الرئيسية لنظام KURDOST لتوجيه وإدارة مفاتيح API"""

    def __init__(self, config_path: str = str(CONFIG_PATH)):
        """
        تهيئة نظام التوجيه

        Args:
            config_path: مسار ملف الإعدادات الذي يحتوي على المفاتيح
        """
        self.config_path = config_path
        self.routing_engine = SmartRoutingEngine(config_path)
        self.request_history: List[Tuple[APIRequest, APIResponse]] = []
        self.max_history_size = 1000
        self.lock = threading.Lock()

        logger.info("تم تهيئة نظام KURDOST Orchestrator بنجاح")

    def _load_config(self) -> Dict[str, Any]:
        """تحميل الإعدادات من ملف"""
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except Exception as e:
            logger.error(f"خطأ في تحميل الإعدادات: {e}")
            return {}

    def _get_provider_config(self, provider: str) -> Optional[Dict[str, Any]]:
        """
        الحصول على إعدادات مزود معين

        Args:
            provider: اسم المزود

        Returns:
            إعدادات المزود أو None إذا لم يكن موجوداً
        """
        config = self._load_config()
        for model in config.get('models', []):
            if model.get('provider', '').strip() == provider:
                return model
        return None

    def _decrypt_key(self, encrypted_key: str) -> str:
        """
        فك تشفير مفتاح API إذا كان مشفراً

        Args:
            encrypted_key: المفتاح المشفر أو النصي

        Returns:
            المفتاح النصي
        """
        # إذا كان المفتاح مشفراً (يبدأ بـ enc:)
        if encrypted_key.startswith("enc:"):
            try:
                from cryptography.fernet import Fernet
                from kurdost_key_store import SecurityManager

                security_manager = SecurityManager(APP_DIR / ".kurdost_security.yaml")
                return security_manager.decrypt_key_if_needed(encrypted_key)
            except Exception as e:
                logger.error(f"خطأ في فك تشفير المفتاح: {e}")
                return encrypted_key

        return encrypted_key

    def _make_request(self, request: APIRequest, provider: str) -> APIResponse:
        """
        إرسال طلب API إلى مزود معين

        Args:
            request: كائن الطلب
            provider: اسم المزود

        Returns:
            كائن الاستجابة
        """
        start_time = time.time()

        try:
            # الحصول على إعدادات المزود
            provider_config = self._get_provider_config(provider)
            if not provider_config:
                return APIResponse(
                    success=False,
                    error=f"لم يتم العثور على إعدادات المزود {provider}",
                    provider=provider
                )

            # الحصول على المفتاح وفك تشفيره إذا لزم الأمر
            api_key = self._decrypt_key(provider_config.get('apiKey', ''))
            if not api_key:
                return APIResponse(
                    success=False,
                    error=f"مفتاح API للمزود {provider} فارغ",
                    provider=provider
                )

            # إعداد رؤوس الطلب
            headers = request.headers.copy()

            # إضافة مفتاح API حسب نوع المزود
            if provider.lower() == 'groq':
                headers['Authorization'] = f'Bearer {api_key}'
            elif provider.lower() == 'sambanova':
                headers['Authorization'] = f'Bearer {api_key}'
            elif provider.lower() == 'openai':
                headers['Authorization'] = f'Bearer {api_key}'
            elif provider.lower() == 'anthropic':
                headers['x-api-key'] = api_key
                headers['anthropic-version'] = '2023-06-01'

            # إرسال الطلب
            response = requests.request(
                method=request.method,
                url=request.endpoint,
                headers=headers,
                params=request.params,
                json=request.body,
                timeout=request.timeout
            )

            # حساب زمن الاستجابة
            latency = (time.time() - start_time) * 1000  # بالميلي ثانية

            # التحقق من نجاح الطلب
            if response.status_code == 200:
                return APIResponse(
                    success=True,
                    data=response.json(),
                    provider=provider,
                    latency=latency
                )
            elif response.status_code == 429:
                # حالة تجاوز الحد المسموح به
                reset_time = None
                if 'Retry-After' in response.headers:
                    try:
                        reset_seconds = int(response.headers['Retry-After'])
                        reset_time = datetime.now() + timedelta(seconds=reset_seconds)
                    except ValueError:
                        pass

                self.routing_engine.handle_rate_limit(provider, reset_time)

                return APIResponse(
                    success=False,
                    error=f"تجاوز الحد المسموح به للمزود {provider}",
                    provider=provider,
                    latency=latency
                )
            else:
                return APIResponse(
                    success=False,
                    error=f"خطأ في الطلب: {response.status_code} - {response.text}",
                    provider=provider,
                    latency=latency
                )

        except Exception as e:
            latency = (time.time() - start_time) * 1000
            return APIResponse(
                success=False,
                error=f"استثناء: {str(e)}",
                provider=provider,
                latency=latency
            )

    def execute_request(self, request: APIRequest, 
                       preferred_provider: Optional[str] = None,
                       max_retries: int = 3) -> APIResponse:
        """
        تنفيذ طلب API باستخدام أفضل مزود متاح

        Args:
            request: كائن الطلب
            preferred_provider: مزود مفضل (اختياري)
            max_retries: أقصى عدد محاولات إعادة المحاولة

        Returns:
            كائن الاستجابة
        """
        # الحصول على المزود المفضل إذا تم تحديده
        provider = preferred_provider

        # إذا لم يتم تحديد مزود مفضل، اختر الأفضل تلقائياً
        if not provider:
            provider = self.routing_engine.get_best_provider()

        # إذا لم يتم العثور على مزود، إرجاع خطأ
        if not provider:
            return APIResponse(
                success=False,
                error="لم يتم العثور على مزود متاح"
            )

        # محاولة إرسال الطلب
        response = self._make_request(request, provider)

        # تحديث مقاييس المزود
        self.routing_engine.update_provider_metrics(
            provider, 
            response.success, 
            response.latency
        )

        # إذا فشل الطلب، حاول مع مزود آخر
        if not response.success and max_retries > 0:
            logger.warning(f"فشل الطلب مع المزود {provider}، محاولة مع مزود آخر...")

            # الحصول على قائمة المزودين المتاحين
            providers = self.routing_engine._get_available_providers()

            # إزالة المزود الفاشل من القائمة
            if provider in providers:
                providers.remove(provider)

            # محاولة مع المزودين المتبقين
            for next_provider in providers:
                next_response = self._make_request(request, next_provider)

                # تحديث مقاييس المزود
                self.routing_engine.update_provider_metrics(
                    next_provider, 
                    next_response.success, 
                    next_response.latency
                )

                # إذا نجح الطلب، إرجاع الاستجابة
                if next_response.success:
                    # تسجيل الاستجابة في السجل
                    with self.lock:
                        if len(self.request_history) >= self.max_history_size:
                            self.request_history.pop(0)
                        self.request_history.append((request, next_response))

                    return next_response

            # إذا فشلت جميع المحاولات، إرجاع الاستجابة الأصلية
            return response

        # تسجيل الاستجابة في السجل
        with self.lock:
            if len(self.request_history) >= self.max_history_size:
                self.request_history.pop(0)
            self.request_history.append((request, response))

        return response

    def get_provider_status(self, provider: str) -> Optional[Dict[str, Any]]:
        """
        الحصول على حالة مزود معين

        Args:
            provider: اسم المزود

        Returns:
            حالة المزود أو None إذا لم يكن موجوداً
        """
        status = self.routing_engine.get_provider_status(provider)
        if status:
            provider_config = self._get_provider_config(provider)
            return {
                'provider': provider,
                'status': status.value,
                'model': provider_config.get('model', '') if provider_config else '',
                'title': provider_config.get('title', '') if provider_config else '',
            }
        return None

    def get_all_providers_status(self) -> Dict[str, Dict[str, Any]]:
        """
        الحصول على حالة جميع المزودين

        Returns:
            قاموس يحتوي على حالة كل مزود ومعلوماته
        """
        all_status = self.routing_engine.get_all_providers_status()

        # إضافة معلومات إضافية من ملف الإعدادات
        for provider, status_info in all_status.items():
            provider_config = self._get_provider_config(provider)
            if provider_config:
                status_info['model'] = provider_config.get('model', '')
                status_info['title'] = provider_config.get('title', '')

        return all_status

    def get_request_history(self, limit: int = 100) -> List[Tuple[APIRequest, APIResponse]]:
        """
        الحصول على سجل الطلبات

        Args:
            limit: أقصى عدد من الطلبات المطلوبة

        Returns:
            قائمة بالطلبات والاستجابات
        """
        with self.lock:
            return self.request_history[-limit:]

    def get_metrics(self) -> Dict[str, Any]:
        """
        الحصول على مقاييس النظام

        Returns:
            قاموس يحتوي على مقاييس النظام
        """
        with self.lock:
            total_requests = len(self.request_history)
            successful_requests = sum(1 for _, response in self.request_history if response.success)
            failed_requests = total_requests - successful_requests

            # حساب متوسط زمن الاستجابة
            avg_latency = 0.0
            if total_requests > 0:
                avg_latency = sum(response.latency for _, response in self.request_history) / total_requests

            # حساب نسبة النجاح
            success_rate = 0.0
            if total_requests > 0:
                success_rate = successful_requests / total_requests

            return {
                'total_requests': total_requests,
                'successful_requests': successful_requests,
                'failed_requests': failed_requests,
                'success_rate': success_rate,
                'avg_latency': avg_latency,
                'providers': self.get_all_providers_status()
            }


# نقطة بداية البرنامج للاختبار
if __name__ == "__main__":
    # إنشاء نظام التوجيه
    orchestrator = KURDOSTOrchestrator()

    # اختبار الحصول على حالة جميع المزودين
    all_status = orchestrator.get_all_providers_status()
    print("حالة جميع المزودين:")
    for provider, status in all_status.items():
        print(f"{provider}: {status}")

    # اختبار تنفيذ طلب
    request = APIRequest(
        endpoint="https://api.groq.com/openai/v1/chat/completions",
        method="POST",
        body={
            "model": "llama3-70b-8192",
            "messages": [{"role": "user", "content": "Hello, how are you?"}],
            "max_tokens": 100
        }
    )

    response = orchestrator.execute_request(request)
    print(f"الاستجابة: {response.success}")
    if response.success:
        print(f"البيانات: {response.data}")
        print(f"المزود: {response.provider}")
        print(f"زمن الاستجابة: {response.latency}ms")
    else:
        print(f"الخطأ: {response.error}")

    # اختبار الحصول على مقاييس النظام
    metrics = orchestrator.get_metrics()
    print("مقاييس النظام:")
    print(metrics)
