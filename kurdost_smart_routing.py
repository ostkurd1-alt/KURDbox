
# -*- coding: utf-8 -*-
"""
KURDOST Smart Routing Engine
طبقة التوجيه الذكية لاختيار أفضل مفتاح API حسب الأداء والجاهزية
"""

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests

# إعداد السجلات
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ProviderStatus(Enum):
    """حالة المزود"""
    ACTIVE = "active"
    RATE_LIMITED = "rate_limited"
    FAILED = "failed"
    UNKNOWN = "unknown"

@dataclass
class ProviderMetrics:
    """مقاييس أداء المزود"""
    provider: str
    success_count: int = 0
    fail_count: int = 0
    total_requests: int = 0
    avg_latency: float = 0.0  # بالميلي ثانية
    last_success_time: Optional[datetime] = None
    last_failure_time: Optional[datetime] = None
    last_check_time: Optional[datetime] = None
    status: ProviderStatus = ProviderStatus.UNKNOWN
    rate_limit_reset_time: Optional[datetime] = None

    @property
    def success_rate(self) -> float:
        """حساب نسبة النجاح"""
        if self.total_requests == 0:
            return 1.0  # افتراضياً 100% للبداية
        return self.success_count / self.total_requests

    @property
    def health_score(self) -> float:
        """
        حساب درجة صحة المزود
        تعتمد على نسبة النجاح، زمن الاستجابة، والوقت منذ آخر فشل
        """
        # وزن نسبة النجاح
        success_weight = 0.5
        # وزن زمن الاستجابة (عكسي - أقل زمن أفضل)
        latency_weight = 0.3
        # وزن الوقت منذ آخر فشل
        recency_weight = 0.2

        # حساب درجة نسبة النجاح (0-1)
        success_score = self.success_rate

        # حساب درجة زمن الاستجابة (0-1)
        # نفترض أن 5000ms هو الحد الأقصى المقبول
        max_latency = 5000.0
        latency_score = max(0, 1 - (self.avg_latency / max_latency))

        # حساب درجة حداثة آخر فشل (0-1)
        # نفترض أن 5 دقائق هي المدة القصوى للاعتبار
        if self.last_failure_time:
            time_since_failure = (datetime.now() - self.last_failure_time).total_seconds()
            recency_score = min(1, time_since_failure / 300)  # 300 ثانية = 5 دقائق
        else:
            recency_score = 1.0

        # حساب الدرجة النهائية
        health_score = (success_score * success_weight) + 
                       (latency_score * latency_weight) + 
                       (recency_score * recency_weight)

        # إذا كان المزود في حالة محدودة أو فاشل، نقلل درجته بشكل كبير
        if self.status == ProviderStatus.RATE_LIMITED:
            health_score *= 0.1
        elif self.status == ProviderStatus.FAILED:
            health_score *= 0.05

        return health_score

    def update_metrics(self, success: bool, latency: float = 0.0):
        """
        تحديث مقاييس الأداء

        Args:
            success: هل كان الطلب ناجحاً
            latency: زمن الاستجابة بالميلي ثانية
        """
        self.total_requests += 1
        self.last_check_time = datetime.now()

        if success:
            self.success_count += 1
            self.last_success_time = datetime.now()
            self.status = ProviderStatus.ACTIVE

            # تحديث متوسط زمن الاستجابة
            if self.avg_latency == 0:
                self.avg_latency = latency
            else:
                self.avg_latency = (self.avg_latency * (self.success_count - 1) + latency) / self.success_count
        else:
            self.fail_count += 1
            self.last_failure_time = datetime.now()

            # تحديث الحالة بناءً على عدد الفشل المتتالي
            if self.fail_count >= 5:
                self.status = ProviderStatus.FAILED


class SmartRoutingEngine:
    """محرك التوجيه الذكي لاختيار أفضل مفتاح API"""

    def __init__(self, config_path: str = "C:/Users/kozer/.continue/config.yaml"):
        """
        تهيئة محرك التوجيه الذكي

        Args:
            config_path: مسار ملف الإعدادات الذي يحتوي على المفاتيح
        """
        self.config_path = config_path
        self.metrics: Dict[str, ProviderMetrics] = {}
        self.metrics_file = Path(config_path).parent / "kurdost_metrics.json"
        self.lock = threading.Lock()

        # تحميل المقاييس المحفوظة
        self._load_metrics()

        # بدء خيط في الخلفية لمراقبة حالة المزودين
        self.monitoring_thread = threading.Thread(target=self._monitor_providers, daemon=True)
        self.monitoring_thread.start()

        logger.info("تم تهيئة محرك التوجيه الذكي بنجاح")

    def _load_metrics(self):
        """تحميل المقاييس من ملف"""
        if self.metrics_file.exists():
            try:
                with open(self.metrics_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                for provider, metrics_data in data.items():
                    metrics = ProviderMetrics(
                        provider=provider,
                        success_count=metrics_data.get('success_count', 0),
                        fail_count=metrics_data.get('fail_count', 0),
                        total_requests=metrics_data.get('total_requests', 0),
                        avg_latency=metrics_data.get('avg_latency', 0.0),
                        last_success_time=datetime.fromisoformat(metrics_data['last_success_time']) if metrics_data.get('last_success_time') else None,
                        last_failure_time=datetime.fromisoformat(metrics_data['last_failure_time']) if metrics_data.get('last_failure_time') else None,
                        last_check_time=datetime.fromisoformat(metrics_data['last_check_time']) if metrics_data.get('last_check_time') else None,
                        status=ProviderStatus(metrics_data.get('status', 'unknown')),
                        rate_limit_reset_time=datetime.fromisoformat(metrics_data['rate_limit_reset_time']) if metrics_data.get('rate_limit_reset_time') else None
                    )
                    self.metrics[provider] = metrics

                logger.info(f"تم تحميل مقاييس {len(self.metrics)} مزود")
            except Exception as e:
                logger.error(f"خطأ في تحميل المقاييس: {e}")
                self.metrics = {}

    def _save_metrics(self):
        """حفظ المقاييس في ملف"""
        try:
            data = {}
            for provider, metrics in self.metrics.items():
                metrics_dict = asdict(metrics)
                # تحويل كائنات datetime إلى سلاسل
                for key, value in metrics_dict.items():
                    if isinstance(value, datetime):
                        metrics_dict[key] = value.isoformat()
                    elif isinstance(value, ProviderStatus):
                        metrics_dict[key] = value.value
                data[provider] = metrics_dict

            with open(self.metrics_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

        except Exception as e:
            logger.error(f"خطأ في حفظ المقاييس: {e}")

    def _get_available_providers(self) -> List[str]:
        """الحصول على قائمة المزودين المتاحين من ملف الإعدادات"""
        try:
            import yaml
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            providers = []
            for model in config.get('models', []):
                provider = model.get('provider', '').strip()
                if provider and provider not in providers:
                    providers.append(provider)

            return providers
        except Exception as e:
            logger.error(f"خطأ في قراءة ملف الإعدادات: {e}")
            return []

    def _monitor_providers(self):
        """مراقبة حالة المزودين في الخلفية"""
        while True:
            try:
                with self.lock:
                    providers = self._get_available_providers()

                    # إضافة مزودين جدد
                    for provider in providers:
                        if provider not in self.metrics:
                            self.metrics[provider] = ProviderMetrics(provider=provider)

                    # التحقق من حالة المزودين
                    for provider, metrics in self.metrics.items():
                        # إعادة تعيين حالة المزود بعد وقت محدد
                        if metrics.status == ProviderStatus.RATE_LIMITED and metrics.rate_limit_reset_time:
                            if datetime.now() >= metrics.rate_limit_reset_time:
                                metrics.status = ProviderStatus.ACTIVE
                                metrics.rate_limit_reset_time = None
                                logger.info(f"تم إعادة تفعيل المزود {provider}")

                        # إعادة تعيين حالة الفشل بعد وقت محدد
                        if metrics.status == ProviderStatus.FAILED and metrics.last_failure_time:
                            time_since_failure = (datetime.now() - metrics.last_failure_time).total_seconds()
                            if time_since_failure > 600:  # 10 دقائق
                                metrics.status = ProviderStatus.ACTIVE
                                logger.info(f"تم إعادة تفعيل المزود {provider} بعد فشل سابق")

                    # حفظ المقاييس
                    self._save_metrics()

                # انتظار قبل التحقق التالي
                time.sleep(60)  # دقيقة واحدة
            except Exception as e:
                logger.error(f"خطأ في مراقبة المزودين: {e}")
                time.sleep(60)

    def get_best_provider(self, model: Optional[str] = None) -> Optional[str]:
        """
        اختيار أفضل مزود بناءً على مقاييس الأداء

        Args:
            model: النموذج المطلوب (اختياري)

        Returns:
            اسم المزود الأفضل أو None إذا لم يكن هناك مزود متاح
        """
        with self.lock:
            providers = self._get_available_providers()

            if not providers:
                logger.warning("لا يوجد مزودين متاحين")
                return None

            # ترتيب المزودين حسب درجة الصحة
            sorted_providers = sorted(
                [(provider, self.metrics.get(provider, ProviderMetrics(provider=provider)).health_score) 
                 for provider in providers],
                key=lambda x: x[1],
                reverse=True
            )

            # اختيار أفضل مزود نشط
            for provider, score in sorted_providers:
                if self.metrics[provider].status == ProviderStatus.ACTIVE:
                    logger.info(f"تم اختيار المزود {provider} مع درجة صحة {score:.2f}")
                    return provider

            # إذا لم يكن هناك مزود نشط، اختر المزود مع أعلى درجة
            if sorted_providers:
                best_provider = sorted_providers[0][0]
                logger.warning(f"تم اختيار المزود {best_provider} على الرغم من عدم نشاطه")
                return best_provider

            return None

    def update_provider_metrics(self, provider: str, success: bool, latency: float = 0.0):
        """
        تحديث مقاييس مزود معين

        Args:
            provider: اسم المزود
            success: هل كان الطلب ناجحاً
            latency: زمن الاستجابة بالميلي ثانية
        """
        with self.lock:
            if provider not in self.metrics:
                self.metrics[provider] = ProviderMetrics(provider=provider)

            self.metrics[provider].update_metrics(success, latency)
            self._save_metrics()

            logger.info(f"تم تحديث مقاييس المزود {provider}: نجاح={success}, زمن={latency}ms")

    def handle_rate_limit(self, provider: str, reset_time: Optional[datetime] = None):
        """
        التعامل مع حالة تجاوز الحد المسموح به

        Args:
            provider: اسم المزود
            reset_time: وقت إعادة تعيين الحد (اختياري)
        """
        with self.lock:
            if provider not in self.metrics:
                self.metrics[provider] = ProviderMetrics(provider=provider)

            self.metrics[provider].status = ProviderStatus.RATE_LIMITED
            self.metrics[provider].rate_limit_reset_time = reset_time or (datetime.now() + timedelta(minutes=5))
            self._save_metrics()

            logger.warning(f"تم تحديد المزود {provider} كمحظور مؤقتاً حتى {self.metrics[provider].rate_limit_reset_time}")

    def get_provider_status(self, provider: str) -> Optional[ProviderStatus]:
        """
        الحصول على حالة مزود معين

        Args:
            provider: اسم المزود

        Returns:
            حالة المزود أو None إذا لم يكن موجوداً
        """
        with self.lock:
            if provider in self.metrics:
                return self.metrics[provider].status
            return None

    def get_all_providers_status(self) -> Dict[str, Dict[str, Any]]:
        """
        الحصول على حالة جميع المزودين

        Returns:
            قاموس يحتوي على حالة كل مزود ومعلوماته
        """
        with self.lock:
            result = {}
            for provider, metrics in self.metrics.items():
                result[provider] = {
                    'status': metrics.status.value,
                    'health_score': metrics.health_score,
                    'success_rate': metrics.success_rate,
                    'avg_latency': metrics.avg_latency,
                    'total_requests': metrics.total_requests,
                    'last_check_time': metrics.last_check_time.isoformat() if metrics.last_check_time else None
                }
            return result


# نقطة بداية البرنامج للاختبار
if __name__ == "__main__":
    # إنشاء محرك التوجيه الذكي
    routing_engine = SmartRoutingEngine()

    # اختبار اختيار أفضل مزود
    best_provider = routing_engine.get_best_provider()
    print(f"أفضل مزود: {best_provider}")

    # اختبار تحديث مقاييس مزود
    routing_engine.update_provider_metrics("Groq", True, 150.0)
    routing_engine.update_provider_metrics("SambaNova", True, 200.0)

    # اختبار الحصول على حالة جميع المزودين
    all_status = routing_engine.get_all_providers_status()
    print(f"حالة المزودين: {json.dumps(all_status, indent=2, ensure_ascii=False)}")
