from django.urls import path
from . import views
from .views import export_consommation_pdf_ar, export_monthly_tickets_single_pdf

urlpatterns = [
    path('', views.ajouter_douar, name='ajouter_douar'),
    path('ajouter-membre/<int:douar_id>/', views.ajouter_membre, name='ajouter_membre'),
    path('update-membre/<int:membre_id>/', views.update_membre, name='update_membre'),
    path('delete-membre/<int:membre_id>/', views.delete_membre, name='delete_membre'),
    path('gerer-inkhirat/<int:membre_id>/', views.gerer_inkhirat, name='gerer_inkhirat'),
    path('gerer-inkhirat_list/<int:membre_id>/', views.gerer_inkhirat_list, name='gerer_inkhirat_list'),
    path('liste-adhesions/<int:douar_id>/', views.liste_adhesions, name='liste_adhesions'),
    # Nouvelles routes pour gérer les douars
    path('update-douar/<int:douar_id>/', views.update_douar, name='update_douar'),
    path('delete-douar/<int:douar_id>/', views.delete_douar, name='delete_douar'),

    path('statistiques/', views.statistiques_inkhirat, name='statistiques_inkhirat'),

    path('export/', views.export_view, name='export_view'),
    path('export/pdf/', views.export_pdf, name='export_pdf'),
    path('export/xlsx/', views.export_xlsx, name='export_xlsx'),

    path('users/', views.user_management, name='user_management'),
    path('consumption/add/', views.add_consumption, name='add_consumption'),
    path('consumptions/add/', views.add_consumptions, name='add_consumptions'),
    path('consumption/<int:consumption_id>/update/', views.update_consumption, name='update_consumption'),
    path('consumption/<int:consumption_id>/delete/', views.delete_consumption, name='delete_consumption'),

    path('user/<int:user_id>/consumptions/', views.user_consumptions, name='user_consumptions'),
    path('api/user/<int:user_id>/last-consumption/', views.get_user_last_consumption, name='get_user_last_consumption'),
    path('reports/consumption/', views.consumption_report, name='consumption_report'),

    # Export
    path('كشف-الاستهلاك/<int:user_id>/', export_consommation_pdf_ar, name='export_releve_pdf_ar'),


    path('api/user/<int:user_id>/next-month/', views.get_user_next_month, name='get_user_next_month'),
    path('api/user/<int:user_id>/check-month-exists/', views.check_month_exists, name='check_month_exists'),

    path('tickets/<int:year>/<int:month>/', export_monthly_tickets_single_pdf, name='monthly_tickets'),




    # Liste des consommations
    path('consommations/', views.consommation_list, name='consommation_list'),

    # Créer une nouvelle consommation
    path('consommations/ajouter/', views.consommation_create, name='consommation_create'),

    # Détail d'une consommation
    path('consommations/<int:pk>/', views.consommation_detail, name='consommation_detail'),

    # Modifier une consommation
    path('consommations/<int:pk>/modifier/', views.consommation_update, name='consommation_update'),

    # Supprimer une consommation (page de confirmation)
    path('consommations/<int:pk>/supprimer/', views.consommation_delete, name='consommation_delete'),

    # Supprimer une consommation (AJAX)
    path('consommations/<int:pk>/delete-ajax/', views.consommation_delete_ajax, name='consommation_delete_ajax'),

    # API pour récupérer la dernière consommation d'un utilisateur
    path('api/users/<int:user_id>/last-consumption/', views.get_user_last_consumption,
         name='user_last_consumption_api'),
    # إضافة استهلاك جديد
    path('ajouter/', views.consommation_create, name='consommation_create'),

    # تفاصيل استهلاك معين
    path('<int:pk>/', views.consommation_detail, name='consommation_detail'),

    # تعديل استهلاك
    path('<int:pk>/modifier/', views.consommation_update, name='consommation_update'),

    # حذف استهلاك - صفحة التأكيد
    path('<int:pk>/supprimer/', views.consommation_delete, name='consommation_delete'),

    # حذف استهلاك - AJAX
    path('<int:pk>/delete-ajax/', views.consommation_delete_ajax, name='consommation_delete_ajax'),

    # APIs للبيانات
    path('api/users/<int:user_id>/last-consumption/',
         views.get_user_last_consumption,
         name='user_last_consumption_api'),

    # إحصائيات سريعة
    path('api/stats/', views.consommation_stats_api, name='consumption_stats_api'),

    # تصدير البيانات
    path('export/excel/', views.export_excel, name='export_excel'),
    path('export/pdf/', views.export_pdf, name='export_pdf'),

    # تقارير متقدمة
    path('reports/', views.consumption_reports, name='consumption_reports'),
    path('reports/user/<int:user_id>/', views.user_detailed_report, name='user_report'),

]