# templatetags/dict_filters.py
from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """
    Permet d'accéder à un élément d'un dictionnaire avec une clé variable
    Usage: {{ my_dict|get_item:my_key }}
    """
    if dictionary is None:
        return None
    return dictionary.get(key)

@register.filter
def multiply(value, arg):
    """Multiplie deux valeurs"""
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return 0

@register.filter
def percentage(value, total):
    """Calcule le pourcentage"""
    try:
        if float(total) == 0:
            return 0
        return round((float(value) / float(total)) * 100, 1)
    except (ValueError, TypeError, ZeroDivisionError):
        return 0

@register.filter
def consumption_color(category):
    """Retourne la classe CSS pour la catégorie de consommation"""
    colors = {
        'low': 'success',
        'medium': 'warning',
        'high': 'danger'
    }
    return colors.get(category, 'secondary')

@register.filter
def month_name_fr(month_number):
    """Retourne le nom du mois en français"""
    months = {
        1: 'Janvier', 2: 'Février', 3: 'Mars', 4: 'Avril',
        5: 'Mai', 6: 'Juin', 7: 'Juillet', 8: 'Août',
        9: 'Septembre', 10: 'Octobre', 11: 'Novembre', 12: 'Décembre'
    }
    return months.get(int(month_number), '')

@register.filter
def format_consumption(value):
    """Formate la valeur de consommation"""
    try:
        val = float(value)
        if val >= 1000:
            return f"{val/1000:.1f}k"
        return f"{val:.1f}"
    except (ValueError, TypeError):
        return "0"