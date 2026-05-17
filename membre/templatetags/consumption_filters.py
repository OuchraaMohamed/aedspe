# في ملف: templatetags/consumption_filters.py

from django import template

register = template.Library()


@register.filter
def lookup(dictionary, key):
    """فلتر للبحث في القاموس - يستخدم للوصول لبيانات الاستهلاك حسب الشهر"""
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None


@register.filter
def get_item(dictionary, key):
    """فلتر آخر للوصول لعنصر في القاموس"""
    return dictionary.get(key)


@register.filter
def multiply(value, arg):
    """فلتر لضرب قيمة في رقم"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0


@register.filter
def arabic_month(date):
    """تحويل التاريخ إلى اسم الشهر بالعربية"""
    if not date:
        return ""

    arabic_months = [
        'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
        'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
    ]

    return arabic_months[date.month - 1]


@register.filter
def consumption_class(consumption_value):
    """إرجاع كلاس CSS حسب قيمة الاستهلاك"""
    try:
        value = float(consumption_value)
        if value > 50:
            return 'consumption-high'
        elif value > 20:
            return 'consumption-medium'
        else:
            return 'consumption-low'
    except (ValueError, TypeError):
        return 'no-data'


@register.filter
def consumption_category_arabic(category):
    """تحويل فئة الاستهلاك إلى العربية"""
    categories = {
        'high': 'مرتفع',
        'medium': 'متوسط',
        'low': 'منخفض'
    }
    return categories.get(category, 'غير محدد')