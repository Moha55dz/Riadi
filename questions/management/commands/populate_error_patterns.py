from django.core.management.base import BaseCommand
from questions.models import ErrorPattern

class Command(BaseCommand):
    help = 'Populates initial ErrorPattern data'

    def handle(self, *args, **kwargs):
        patterns = [
            {
                'name': 'خطأ في الإشارة',
                'description': 'أخطاء تتعلق بالإشارات الموجبة والسالبة.',
                'remediation_statagy': 'تذكر أن طرح رقم سالب يعادل إضافة رقم موجب، وضرب رقمين سالبين يعطي نتيجة موجبة.'
            },
            {
                'name': 'خطأ في العملية العكسية',
                'description': 'استخدام العملية العكسية الخاطئة (على سبيل المثال، الطرح بدلاً من القسمة).',
                'remediation_statagy': 'لعزل x، استخدم العملية العكسية. إذا كانت x مضروبة في رقم، فاقسم على هذا الرقم.'
            },
            {
                'name': 'خطأ في نقل الحدود',
                'description': 'نسيان تغيير الإشارة عند نقل حد عبر علامة التساوي.',
                'remediation_statagy': 'عند نقل حد إلى الطرف الآخر من المعادلة، يجب عليك تغيير إشارته.'
            },
            {
                'name': 'خطأ في الحساب',
                'description': 'خطأ حسابي بسيط.',
                'remediation_statagy': 'تأكد جيداً من عمليات الجمع والطرح والضرب والقسمة.'
            }
        ]

        for p in patterns:
            obj, created = ErrorPattern.objects.get_or_create(
                name=p['name'],
                defaults={
                    'description': p['description'],
                    'remediation_statagy': p['remediation_statagy']
                }
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f"Created pattern: {p['name']}"))
            else:
                self.stdout.write(f"Pattern already exists: {p['name']}")
