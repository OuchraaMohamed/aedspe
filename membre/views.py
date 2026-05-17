import pandas as pd
from django.urls import reverse
from reportlab.lib.units import inch
import os
from io import BytesIO
from django.conf import settings
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from .models import Douar, Membre, Inkhirat
import arabic_reshaper
from bidi.algorithm import get_display
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from datetime import datetime




def ajouter_douar(request):
    if request.method == 'POST':
        nom = request.POST.get('nom')
        if nom:
            Douar.objects.create(nom=nom)
            messages.success(request, f'تم إضافة الدوار "{nom}" بنجاح')
            return redirect('ajouter_douar')
    douars = Douar.objects.all().order_by('nom')  # جلب جميع الدواوير مرتبة حسب الاسم
    return render(request, 'ajouter_douar.html', {'douars': douars})


def update_douar(request, douar_id):
    douar = get_object_or_404(Douar, id=douar_id)

    if request.method == 'POST':
        nom = request.POST.get('nom')
        if nom:
            douar.nom = nom
            douar.save()
            messages.success(request, f'تم تحديث الدوار بنجاح إلى "{nom}"')
            return redirect('ajouter_douar')

    # في حالة GET، يمكن استخدام نفس الصفحة مع تعبئة البيانات
    douars = Douar.objects.all().order_by('nom')
    return render(request, 'ajouter_douar.html', {'douars': douars, 'douar_to_edit': douar})


def delete_douar(request, douar_id):
    douar = get_object_or_404(Douar, id=douar_id)
    nom = douar.nom  # حفظ الاسم قبل الحذف للرسالة

    # التحقق من وجود أعضاء مرتبطين بالدوار قبل الحذف
    membres_count = Membre.objects.filter(douar=douar).count()

    if membres_count > 0:
        messages.error(request, f'لا يمكن حذف الدوار "{nom}" لأنه يحتوي على {membres_count} عضو')
    else:
        douar.delete()
        messages.success(request, f'تم حذف الدوار "{nom}" بنجاح')

    return redirect('ajouter_douar')


# Add Member
def ajouter_membre(request, douar_id):
    douar = Douar.objects.get(id=douar_id)
    if request.method == 'POST':
        nom = request.POST.get('nom')
        if nom:
            Membre.objects.create(nom=nom, douar=douar)
            return redirect('ajouter_membre', douar_id=douar_id)

    # Retrieve all members associated with the specific Douar
    membres = Membre.objects.filter(douar=douar)
    return render(request, 'ajouter_membre.html', {'douar': douar, 'membres': membres})


# Update Member
def update_membre(request, membre_id):
    membre = get_object_or_404(Membre, id=membre_id)
    if request.method == 'POST':
        membre.nom = request.POST.get('nom')
        membre.save()
        return redirect('ajouter_membre', douar_id=membre.douar.id)

    return render(request, 'update_membre.html', {'membre': membre})


# Delete Member
def delete_membre(request, membre_id):
    membre = get_object_or_404(Membre, id=membre_id)
    douar_id = membre.douar.id  # Save the Douar ID before deletion
    membre.delete()
    return redirect('ajouter_membre', douar_id=douar_id)

from django.shortcuts import render, get_object_or_404, redirect
def gerer_inkhirat(request, membre_id):
    membre = get_object_or_404(Membre, id=membre_id)
    annees = list(range(2015, 2027))

    if request.method == 'POST':
        for annee in annees:
            est_inscrit = request.POST.get(f"annee_{annee}") == 'on'
            inkhirat, _ = Inkhirat.objects.get_or_create(membre=membre, annee=annee)
            inkhirat.est_inscrit = est_inscrit
            inkhirat.save()
        return redirect('ajouter_membre', douar_id=membre.douar.id)

    adhesions = {i.annee: i.est_inscrit for i in Inkhirat.objects.filter(membre=membre)}
    return render(request, 'gerer_inkhirat.html', {
        'membre': membre,
        'annees': annees,
        'adhesions': adhesions,
    })

def gerer_inkhirat_list(request, membre_id):
    membre = get_object_or_404(Membre, id=membre_id)
    annees = list(range(2015, 2027))

    if request.method == 'POST':
        for annee in annees:
            est_inscrit = request.POST.get(f"annee_{annee}") == 'on'
            inkhirat, _ = Inkhirat.objects.get_or_create(membre=membre, annee=annee)
            inkhirat.est_inscrit = est_inscrit
            inkhirat.save()
        return redirect('liste_adhesions', douar_id=membre.douar.id)

    adhesions = {i.annee: i.est_inscrit for i in Inkhirat.objects.filter(membre=membre)}
    return render(request, 'gerer_inkhirat_list.html', {
        'membre': membre,
        'annees': annees,
        'adhesions': adhesions,
    })


def liste_adhesions(request, douar_id):
    douar = get_object_or_404(Douar, id=douar_id)
    membres = Membre.objects.filter(douar=douar)
    annees = list(range(2015, 2025))

    membres_adhesions = []
    for membre in membres:
        # Obtenir les années pour lesquelles le membre est inscrit
        annees_inscrites = set(
            Inkhirat.objects.filter(membre=membre, est_inscrit=True).values_list('annee', flat=True)
        )
        # Créer une liste True/False pour chaque année
        etat_adhesions = [annee in annees_inscrites for annee in annees]
        membres_adhesions.append((membre, etat_adhesions))

    return render(request, 'liste_adhesions.html', {
        'douar': douar,
        'annees': annees,
        'membres_adhesions': membres_adhesions,
    })



def statistiques_inkhirat(request):
    """
    Vue optimisée pour afficher les statistiques des inscriptions par douar et par année.
    Utilise des requêtes agrégées pour réduire le nombre d'accès à la base de données.
    """
    # Années à afficher (peut être configuré dans les paramètres ou la base de données)
    annees = list(range(2015, 2027))

    # Récupération des douars avec préchargement des membres associés
    douars = Douar.objects.all().prefetch_related('membre_set')

    # Récupération du nombre total d'inscriptions par douar et par année en une seule requête
    adhesions_par_douar_annee = Inkhirat.objects.filter(
        est_inscrit=True
    ).values(
        'membre__douar', 'annee'
    ).annotate(
        total=Count('id')
    ).order_by('membre__douar', 'annee')

    # Organisation des données dans un dictionnaire pour un accès rapide
    adhesions_dict = {}
    for adhesion in adhesions_par_douar_annee:
        douar_id = adhesion['membre__douar']
        annee = adhesion['annee']
        total = adhesion['total']

        if douar_id not in adhesions_dict:
            adhesions_dict[douar_id] = {}

        adhesions_dict[douar_id][annee] = total

    # Construction des statistiques pour chaque douar
    stats = []
    for douar in douars:
        # Nombre total de membres dans ce douar
        total_membres = douar.membre_set.count()

        # Préparation des données d'adhésion par année
        adhesions = []
        adhesions_douar_dict = {}

        for annee in annees:
            # Récupération du nombre d'adhésions pour cette année (0 si non trouvé)
            count = adhesions_dict.get(douar.id, {}).get(annee, 0)
            adhesions.append(count)
            adhesions_douar_dict[annee] = count

        # Construction de la ligne de statistiques pour ce douar
        ligne = {
            'douar': douar.nom,
            'total': total_membres,
            'adhesions': adhesions,
            'adhesions_dict': adhesions_douar_dict  # Pour l'affichage mobile
        }
        stats.append(ligne)

    # Statistiques globales pour les cartes résumées
    total_membres = Membre.objects.count()
    total_inkhirat = Inkhirat.objects.filter(est_inscrit=True).count()
    total_douars = douars.count()

    # Construction du contexte pour le template
    context = {
        'annees': annees,
        'stats': stats,
        'total_membres': total_membres,
        'total_inkhirat': total_inkhirat,
        'total_douars': total_douars
    }

    return render(request, 'statistiques_inkhirat.html', context)



def export_view(request):
    """Vue principale pour afficher la page d'export"""
    douars = Douar.objects.all()
    return render(request, 'export.html', {'douars': douars})




# Charger les polices
amiri_font_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'fonts', 'Amiri-Regular.ttf')
dejavu_font_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'fonts', 'DejaVuSans.ttf')

pdfmetrics.registerFont(TTFont('Amiri', amiri_font_path))
pdfmetrics.registerFont(TTFont('DejaVuSans', dejavu_font_path))

def reshape_ar(text):
    """Formate le texte arabe pour un affichage correct"""
    return get_display(arabic_reshaper.reshape(text))

def export_pdf(request):
    douar_id = request.GET.get('douar_id')
    response = HttpResponse(content_type='application/pdf')

    if douar_id:
        douar = Douar.objects.get(id=douar_id)
        filename = f'inkhirat_{douar.nom}_2015_2024.pdf'
    else:
        filename = 'inkhirat_tous_douars_2015_2024.pdf'

    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=0.01 * inch,
        rightMargin=0.7 * inch,
        leftMargin=0.7 * inch,
        bottomMargin=0.01 * inch
    )
    elements = []

    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ArabicTitle',
        fontName='Amiri',
        fontSize=18,
        alignment=TA_CENTER,
        textColor=colors.darkblue,
    )

    normal_ar_style = ParagraphStyle(
        'ArabicNormal',
        fontName='Amiri',
        fontSize=12,
        alignment=TA_RIGHT,
    )

    # Logo
    logo_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'images', 'logo.jpg')
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=1 * inch, height=1 * inch)
        logo.hAlign = 'CENTER'
        elements.append(logo)
        elements.append(Spacer(1, 20))

    # Titre principal
    title_text = f" لائحة الانخراط - {douar.nom}  2015 - 2024" if douar_id else "لائحة الانخراط - جميع الدواوير 2015 - 2024"
    title = Paragraph(reshape_ar(title_text), title_style)
    elements.append(title)
    elements.append(Spacer(1, 30))

    douars = [Douar.objects.get(id=douar_id)] if douar_id else Douar.objects.all()

    for douar in douars:
        if len(douars) > 1:
            douar_title = Paragraph(reshape_ar(f"الدوار: {douar.nom}"), normal_ar_style)
            elements.append(douar_title)
            elements.append(Spacer(1, 15))

        membres = Membre.objects.filter(douar=douar)

        if membres.exists():
            years = list(range(2024, 2014, -1))  # Années de droite à gauche

            # En-tête : année + الاسم + العدد
            header = [str(year) for year in years] + [reshape_ar('الاسم'), reshape_ar('العدد')]
            data = [header]

            for idx, membre in enumerate(membres, start=1):
                row = []
                for year in years:
                    inkhirat = Inkhirat.objects.filter(membre=membre, annee=year).first()
                    row.append('✓' if inkhirat and inkhirat.est_inscrit else '') #✗
                row.append(reshape_ar(membre.nom))  # nom
                row.append(str(idx))  # العدد
                data.append(row)

            table = Table(data, repeatRows=1)

            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),

                ('FONTNAME', (0, 1), (-3, -1), 'DejaVuSans'),  # ✓ ✗
                ('FONTNAME', (-2, 1), (-1, -1), 'Amiri'),      # الاسم, العدد

                ('FONTNAME', (0, 0), (-3, 0), 'DejaVuSans'),   # En-tête années
                ('FONTNAME', (-2, 0), (-1, 0), 'Amiri'),       # En-tête arabe

                ('FONTSIZE', (0, 0), (-1, 0), 11),
                ('FONTSIZE', (0, 1), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.white]),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
            ]))

            elements.append(table)
            elements.append(Spacer(1, 30))
        else:
            no_data = Paragraph(reshape_ar("لا توجد بيانات لهذا الدوار"), normal_ar_style)
            elements.append(no_data)
            elements.append(Spacer(1, 30))

    doc.build(elements)
    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    return response

from openpyxl.styles import Alignment

def export_xlsx(request):
    """Export des données en format XLSX avec support pour l'arabe (alignement à droite)"""
    douar_id = request.GET.get('douar_id')

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    if douar_id:
        douar = Douar.objects.get(id=douar_id)
        filename = f'inkhirat_{douar.nom}_2015_2024.xlsx'
    else:
        filename = 'inkhirat_tous_douars_2015_2024.xlsx'

    response['Content-Disposition'] = f'attachment; filename="{filename}"'

    with pd.ExcelWriter(response, engine='openpyxl') as writer:
        douars = [Douar.objects.get(id=douar_id)] if douar_id else Douar.objects.all()

        for douar in douars:
            membres = Membre.objects.filter(douar=douar)

            if membres.exists():
                data = []

                for idx, membre in enumerate(membres, start=1):
                    row = {'العدد': idx, 'الاسم': membre.nom}
                    for year in range(2024, 2014, -1):  # De 2024 à 2015
                        inkhirat = Inkhirat.objects.filter(membre=membre, annee=year).first()
                        row[str(year)] = '✓' if inkhirat and inkhirat.est_inscrit else ' '
                    data.append(row)

                # Organiser les colonnes
                columns_order = ['العدد', 'الاسم'] + [str(y) for y in range(2014, 2024, +1)]
                df = pd.DataFrame(data)[columns_order]

                # Nom de la feuille
                sheet_name = douar.nom[:31]
                df.to_excel(writer, sheet_name=sheet_name, index=False)

                # Styliser avec openpyxl
                worksheet = writer.sheets[sheet_name]
                alignment_right = Alignment(horizontal='right')

                for col_cells in worksheet.columns:
                    max_length = 0
                    column_letter = col_cells[0].column_letter
                    for cell in col_cells:
                        if cell.column_letter in ['A', 'B']:  # العدد et الاسم
                            cell.alignment = alignment_right
                        try:
                            if cell.value:
                                max_length = max(max_length, len(str(cell.value)))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width

                # Définir la direction de la feuille de droite à gauche (RTL)
                worksheet.sheet_view.rightToLeft = True

    return response



def user_management(request):
    """Vue pour gérer les utilisateurs"""
    if request.method == 'POST':
        numero_3adad = request.POST.get('numero_3adad')
        nom = request.POST.get('nom')
        tarif_special = request.POST.get('tarif_special') == 'on'

        try:
            # Vérifier si le numéro d'compteur existe déjà
            if Utilisateur.objects.filter(numero_3adad=numero_3adad).exists():
                messages.error(request, f'رقم العداد {numero_3adad} موجود بالفعل!')
            else:
                # Créer un nouveau utilisateur
                user = Utilisateur.objects.create(
                    numero_3adad=numero_3adad,
                    nom=nom,
                    tarif_special=tarif_special
                )
                messages.success(request, f'تم إضافة المستخدم {nom} بنجاح!')

        except Exception as e:
            messages.error(request, f'حدث خطأ أثناء إضافة المستخدم: {str(e)}')

    # جلب جميع المستخدمين
    users = Utilisateur.objects.all().order_by('id')

    context = {
        'users': users,
    }

    return render(request, 'EauxConsum/user_management.html', context)


# Ajouter cette fonction dans votre views.py

@require_http_methods(["GET"])
def check_month_exists(request, user_id):
    """Vérifier si un mois donné existe déjà pour un utilisateur"""
    try:
        user = get_object_or_404(Utilisateur, id=user_id)
        month_str = request.GET.get('month')

        if not month_str:
            return JsonResponse({'success': False, 'error': 'Mois non spécifié'})

        # Convertir le mois en date
        try:
            month_date = datetime.strptime(month_str, '%Y-%m').date()
        except ValueError:
            return JsonResponse({'success': False, 'error': 'Format de mois invalide'})

        # Vérifier l'existence
        exists = Consommation.objects.filter(
            user=user,
            mois=month_date
        ).exists()

        return JsonResponse({
            'success': True,
            'exists': exists,
            'month': month_str
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@require_http_methods(["GET"])
def get_user_next_month(request, user_id):
    """API pour obtenir le mois recommandé pour le prochain enregistrement"""
    try:
        user = get_object_or_404(Utilisateur, id=user_id)

        # Récupérer le dernier mois enregistré
        last_consumption = Consommation.objects.filter(
            user=user
        ).order_by('-mois').first()

        if last_consumption:
            # Calculer le mois suivant
            last_month = last_consumption.mois

            # Ajouter un mois
            if last_month.month == 12:
                next_month = last_month.replace(year=last_month.year + 1, month=1)
            else:
                next_month = last_month.replace(month=last_month.month + 1)

            recommended_month = next_month.strftime('%Y-%m')
        else:
            # Si aucun enregistrement, utiliser le mois actuel
            recommended_month = datetime.now().strftime('%Y-%m')

        return JsonResponse({
            'success': True,
            'recommended_month': recommended_month,
            'last_consumption': last_consumption.cons_actuel if last_consumption else 0
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


@require_http_methods(["POST"])
def add_consumption(request):
    """إضافة استهلاك جديد لمستخدم"""
    user_id = request.POST.get('user_id')
    mois = request.POST.get('mois')
    cons_actuel = request.POST.get('cons_actuel')
    cons_dernier = request.POST.get('cons_dernier')

    try:
        # التحقق من صحة البيانات
        if not all([user_id, mois, cons_actuel, cons_dernier]):
            messages.error(request, 'جميع الحقول مطلوبة!')
            return redirect('user_management')

        # جلب المستخدم
        user = get_object_or_404(Utilisateur, id=user_id)

        # تحويل البيانات
        cons_actuel = float(cons_actuel)
        cons_dernier = float(cons_dernier)

        # التحقق من منطقية الاستهلاك
        if cons_actuel < cons_dernier:
            messages.error(request, 'الاستهلاك الحالي لا يمكن أن يكون أقل من الاستهلاك السابق!')
            return redirect('user_management')

        # تحويل تاريخ الشهر
        try:
            mois_date = datetime.strptime(mois, '%Y-%m').date()
        except ValueError:
            messages.error(request, 'تنسيق التاريخ غير صحيح!')
            return redirect('user_management')

        # التحقق من عدم وجود استهلاك لنفس الشهر
        if Consommation.objects.filter(user=user, mois=mois_date).exists():
            messages.error(request,
                           f'يوجد بالفعل استهلاك مسجل للمستخدم {user.nom} في شهر {mois_date.strftime("%Y-%m")}!')
            return redirect('user_management')

        # إنشاء الاستهلاك (السعر سيحسب تلقائياً في دالة save)
        consommation = Consommation.objects.create(
            user=user,
            mois=mois_date,
            cons_actuel=cons_actuel,
            cons_dernier=cons_dernier
        )

        messages.success(request,
                         f'تم إضافة استهلاك {user.nom} لشهر {mois_date.strftime("%Y-%m")} بنجاح! '
                         f'السعر: {consommation.prix} درهم'
                         )

    except ValueError:
        messages.error(request, 'قيم الاستهلاك يجب أن تكون أرقام صحيحة!')
    except Exception as e:
        messages.error(request, f'حدث خطأ أثناء إضافة الاستهلاك: {str(e)}')

    return redirect('user_management')


@require_http_methods(["POST"])
def add_consumptions(request):
    """إضافة استهلاك جديد لمستخدم"""
    user_id = request.POST.get('user_id')
    mois = request.POST.get('mois')
    cons_actuel = request.POST.get('cons_actuel')
    cons_dernier = request.POST.get('cons_dernier')

    try:
        # التحقق من صحة البيانات
        if not all([user_id, mois, cons_actuel, cons_dernier]):
            messages.error(request, 'جميع الحقول مطلوبة!')
            return redirect(reverse('user_consumptions', kwargs={'user_id': user_id}))


        # جلب المستخدم
        user = get_object_or_404(Utilisateur, id=user_id)

        # تحويل البيانات
        cons_actuel = float(cons_actuel)
        cons_dernier = float(cons_dernier)

        # التحقق من منطقية الاستهلاك
        if cons_actuel < cons_dernier:
            messages.error(request, 'الاستهلاك الحالي لا يمكن أن يكون أقل من الاستهلاك السابق!')
            return redirect(reverse('user_consumptions', kwargs={'user_id': user_id}))


        # تحويل تاريخ الشهر
        try:
            mois_date = datetime.strptime(mois, '%Y-%m').date()
        except ValueError:
            messages.error(request, 'تنسيق التاريخ غير صحيح!')
            return redirect(reverse('user_consumptions', kwargs={'user_id': user_id}))


        # التحقق من عدم وجود استهلاك لنفس الشهر
        if Consommation.objects.filter(user=user, mois=mois_date).exists():
            messages.error(request,
                           f'يوجد بالفعل استهلاك مسجل للمستخدم {user.nom} في شهر {mois_date.strftime("%Y-%m")}!')
            return redirect(reverse('user_consumptions', kwargs={'user_id': user_id}))


        # إنشاء الاستهلاك (السعر سيحسب تلقائياً في دالة save)
        consommation = Consommation.objects.create(
            user=user,
            mois=mois_date,
            cons_actuel=cons_actuel,
            cons_dernier=cons_dernier
        )

        messages.success(request,
                         f'تم إضافة استهلاك {user.nom} لشهر {mois_date.strftime("%Y-%m")} بنجاح! '
                         f'السعر: {consommation.prix} درهم'
                         )

    except ValueError:
        messages.error(request, 'قيم الاستهلاك يجب أن تكون أرقام صحيحة!')
    except Exception as e:
        messages.error(request, f'حدث خطأ أثناء إضافة الاستهلاك: {str(e)}')

    return redirect(reverse('user_consumptions', kwargs={'user_id': user_id}))



def user_consumptions(request, user_id):
    """عرض استهلاك مستخدم معين"""
    user = get_object_or_404(Utilisateur, id=user_id)
    consumptions = Consommation.objects.filter(user=user).order_by('-mois')

    # حساب الإحصائيات
    total_consumption = sum(c.cons_actuel - c.cons_dernier for c in consumptions)
    total_price = sum(c.prix for c in consumptions)
    average_consumption = total_consumption / len(consumptions) if consumptions else 0

    context = {
        'user': user,
        'consumptions': consumptions,
        'stats': {
            'total_consumption': total_consumption,
            'total_price': total_price,
            'average_consumption': average_consumption,
            'months_count': len(consumptions)
        }
    }

    return render(request, 'EauxConsum/user_consumptions.html', context)


def get_user_last_consumption(request, user_id):
    """الحصول على آخر استهلاك للمستخدم (للـ AJAX)"""
    try:
        user = get_object_or_404(Utilisateur, id=user_id)
        last_consumption = Consommation.objects.filter(user=user).order_by('-mois').first()

        if last_consumption:
            return JsonResponse({
                'success': True,
                'last_consumption': last_consumption.cons_actuel,
                'last_month': last_consumption.mois.strftime('%Y-%m')
            })
        else:
            return JsonResponse({
                'success': True,
                'last_consumption': 0,
                'last_month': None
            })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


from django.shortcuts import render
from django.db.models import Sum, Avg, Count, F
from django.db.models.functions import TruncMonth
from .models import Consommation, Utilisateur
from decimal import Decimal


def consumption_report(request):
    """تقرير شامل للاستهلاك"""

    # تقرير شهري مع حساب الاستهلاك الصحيح
    monthly_report = (Consommation.objects
                      .annotate(
        month=TruncMonth('mois'),
        consumption_diff=F('cons_actuel') - F('cons_dernier')
    )
                      .values('month')
                      .annotate(
        total_users=Count('user', distinct=True),
        total_consumption=Sum('consumption_diff'),
        total_revenue=Sum('prix'),
        avg_consumption=Avg('consumption_diff')
    )
                      .filter(total_consumption__isnull=False)
                      .order_by('-month')
                      )

    # أفضل المستخدمين استهلاكاً
    top_consumers_data = []
    top_consumers_queryset = (Utilisateur.objects
                              .annotate(
        total_consumption=Sum(
            F('consommations__cons_actuel') - F('consommations__cons_dernier')
        ),
        total_spent=Sum('consommations__prix'),
        months_count=Count('consommations', distinct=True)
    )
                              .filter(total_consumption__isnull=False, total_consumption__gt=0)
                              .order_by('-total_consumption')[:10]
                              )

    # حساب المتوسط الشهري لكل مستخدم
    for user in top_consumers_queryset:
        user.average_monthly = (user.total_consumption / user.months_count) if user.months_count > 0 else 0
        top_consumers_data.append(user)

    # المستخدمين بدون استهلاك
    users_without_consumption = Utilisateur.objects.filter(consommations__isnull=True, actif=True)

    # إحصائيات عامة
    total_users = Utilisateur.objects.filter(actif=True).count()
    total_consumptions = Consommation.objects.count()

    # حساب إجمالي الإيرادات والاستهلاك
    total_stats = Consommation.objects.aggregate(
        total_revenue=Sum('prix'),
        total_consumption=Sum(F('cons_actuel') - F('cons_dernier'))
    )

    # إيرادات الشهر الحالي
    current_month_revenue = Decimal('0.00')
    if monthly_report.exists():
        current_month_revenue = monthly_report.first()['total_revenue'] or Decimal('0.00')

    # عدد المستخدمين بدون سجل
    users_without_consumption_count = users_without_consumption.count()

    context = {
        'monthly_report': monthly_report,
        'top_consumers': top_consumers_data,
        'users_without_consumption': users_without_consumption,
        'total_users': total_users,
        'total_consumptions': total_consumptions,
        'total_revenue': total_stats['total_revenue'] or Decimal('0.00'),
        'total_consumption': total_stats['total_consumption'] or 0,
        'current_month_revenue': current_month_revenue,
        'users_without_consumption_count': users_without_consumption_count,
    }

    return render(request, 'EauxConsum/consumption_report.html', context)
@require_http_methods(["POST"])
def update_consumption(request, consumption_id):
    """تحديث بيانات الاستهلاك"""
    consumption = get_object_or_404(Consommation, id=consumption_id)

    mois = request.POST.get('mois')
    cons_actuel = request.POST.get('cons_actuel')
    cons_dernier = request.POST.get('cons_dernier')

    try:
        # التحقق من صحة البيانات
        if not all([mois, cons_actuel, cons_dernier]):
            messages.error(request, 'جميع الحقول مطلوبة!')
            return redirect('user_consumptions', user_id=consumption.user.id)

        # تحويل البيانات
        cons_actuel = float(cons_actuel)
        cons_dernier = float(cons_dernier)

        # التحقق من منطقية الاستهلاك
        if cons_actuel < cons_dernier:
            messages.error(request, 'الاستهلاك الحالي لا يمكن أن يكون أقل من الاستهلاك السابق!')
            return redirect('user_consumptions', user_id=consumption.user.id)

        # تحويل تاريخ الشهر
        try:
            mois_date = datetime.strptime(mois, '%Y-%m').date()
        except ValueError:
            messages.error(request, 'تنسيق التاريخ غير صحيح!')
            return redirect('user_consumptions', user_id=consumption.user.id)

        # التحقق من عدم تكرار الشهر (باستثناء الاستهلاك الحالي)
        if Consommation.objects.filter(
                user=consumption.user,
                mois=mois_date
        ).exclude(id=consumption_id).exists():
            messages.error(request,
                           f'يوجد بالفعل استهلاك مسجل للمستخدم {consumption.user.nom} في شهر {mois_date.strftime("%Y-%m")}!')
            return redirect('user_consumptions', user_id=consumption.user.id)

        # تحديث البيانات
        consumption.mois = mois_date
        consumption.cons_actuel = cons_actuel
        consumption.cons_dernier = cons_dernier
        consumption.save()  # السعر سيحسب تلقائياً

        messages.success(request,
                         f'تم تحديث استهلاك {consumption.user.nom} لشهر {mois_date.strftime("%Y-%m")} بنجاح! '
                         f'السعر الجديد: {consumption.prix} درهم'
                         )

    except ValueError:
        messages.error(request, 'قيم الاستهلاك يجب أن تكون أرقام صحيحة!')
    except Exception as e:
        messages.error(request, f'حدث خطأ أثناء تحديث الاستهلاك: {str(e)}')

    return redirect('user_consumptions', user_id=consumption.user.id)


@require_http_methods(["POST"])
def delete_consumption(request, consumption_id):
    """حذف الاستهلاك"""
    consumption = get_object_or_404(Consommation, id=consumption_id)
    user_id = consumption.user.id
    user_name = consumption.user.nom
    month = consumption.mois.strftime("%Y-%m")

    try:
        consumption.delete()
        messages.success(request, f'تم حذف استهلاك {user_name} لشهر {month} بنجاح!')
    except Exception as e:
        messages.error(request, f'حدث خطأ أثناء حذف الاستهلاك: {str(e)}')

    return redirect('user_consumptions', user_id=user_id)

# قائمة الـ URLs المطلوبة في urls.py


# تحميل الخطوط
amiri_font_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'fonts', 'Amiri-Regular.ttf')
dejavu_font_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'fonts', 'DejaVuSans.ttf')

pdfmetrics.registerFont(TTFont('Amiri', amiri_font_path))
pdfmetrics.registerFont(TTFont('DejaVuSans', dejavu_font_path))


def reshape_ar(text):
    """إعادة تشكيل النص العربي لعرضه من اليمين لليسار"""
    return get_display(arabic_reshaper.reshape(text))

def export_consommation_pdf_ar(request, user_id):
    user = Utilisateur.objects.get(pk=user_id)
    consommations = user.consommations.order_by('mois')

    # إعداد الاستجابة
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="كشف_الاستهلاك_{user.nom}.pdf"'

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=0.5*cm,
        rightMargin=0.7*cm,
        leftMargin=0.7*cm,
        bottomMargin=0.5*cm
    )

    elements = []

    # أنماط النص
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'ArabicTitle',
        fontName='Amiri',
        fontSize=18,
        alignment=TA_CENTER,
        textColor=colors.darkblue,
    )
    normal_ar_style = ParagraphStyle(
        'ArabicNormal',
        fontName='Amiri',
        fontSize=12,
        alignment=TA_RIGHT,
    )

    # --- الشعار ---
    logo_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'images', 'logo.jpg')
    if os.path.exists(logo_path):
        logo = Image(logo_path, width=2*cm, height=2*cm)
        logo.hAlign = 'CENTER'
        elements.append(logo)
        elements.append(Spacer(1, 10))

    # --- العنوان ---
    title = Paragraph(reshape_ar(f"كشف استهلاك الماء للمستعمل: {user.nom}"), title_style)
    elements.append(title)
    elements.append(Spacer(1, 20))

    # --- معلومات المستعمل ---
    info_text = (
        f"{reshape_ar(user.nom)} : {reshape_ar('الاسم')}<br/>"
        f"{user.numero_3adad} : {reshape_ar('رقم العداد')} <br/>"
    )
    elements.append(Paragraph(info_text, normal_ar_style))
    #elements.ha
    elements.append(Spacer(1, 15))

    # --- جدول الاستهلاك RTL ---
    # العناوين بالعكس (RTL)
    data = [
        [reshape_ar("السعر (درهم)"),
         reshape_ar("الاستهلاك (طن)"),
         reshape_ar("القراءة الحالية"),
         reshape_ar("القراءة السابقة"),
         reshape_ar("الشهر")]
    ]

    total_volume_ton = Decimal("0.00")
    total_price = Decimal("0.00")

    for conso in consommations:
        volume_ton = (conso.cons_actuel - conso.cons_dernier)   # التحويل إلى طن
        data.append([
            f"{conso.prix:.2f}",
            f"{volume_ton:.2f}",
            f"{conso.cons_actuel:.0f}",
            f"{conso.cons_dernier:.0f}",
            conso.mois.strftime("%Y-%m")
        ])
        total_volume_ton += Decimal(volume_ton)
        total_price += conso.prix

    # الإجمالي في آخر الصف
    data.append([
        f"{total_price:.2f}",
        f"{total_volume_ton:.2f}",
        "",
        "",
        reshape_ar("الإجمالي")
    ])

    table = Table(data, colWidths=[3*cm, 3*cm, 4*cm, 4*cm, 3*cm])

    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Amiri'),  # العناوين
        ('FONTNAME', (0, 1), (-1, -1), 'DejaVuSans'),  # القيم الرقمية
        ('FONTNAME', (-1, 1), (-1, -1), 'DejaVuSans'),  # الشهر أرقام
        ('FONTNAME', (4, -1), (4, -1), 'Amiri'),  # "الإجمالي"
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
    ]))

    elements.append(table)
    doc.build(elements)

    pdf = buffer.getvalue()
    buffer.close()
    response.write(pdf)
    return response


import os
from io import BytesIO
from decimal import Decimal
from datetime import datetime
import arabic_reshaper
from bidi.algorithm import get_display
from django.http import HttpResponse
from django.conf import settings
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm, mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, KeepTogether, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.graphics.shapes import Drawing, Rect, Line, Circle

# تحميل الخطوط
amiri_font_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'fonts', 'Amiri-Regular.ttf')
dejavu_font_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'fonts', 'DejaVuSans.ttf')

pdfmetrics.registerFont(TTFont('Amiri', amiri_font_path))
pdfmetrics.registerFont(TTFont('DejaVuSans', dejavu_font_path))


def reshape_ar(text):
    """إعادة تشكيل النص العربي لعرضه من اليمين لليسار"""
    return get_display(arabic_reshaper.reshape(text))


from reportlab.platypus import Table, TableStyle, Paragraph, Image, KeepTogether, Spacer
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.lib.units import cm, mm
import os
from bidi.algorithm import get_display

def ar_text(txt):
    """Préparer un texte arabe correctement affiché avec reshape_ar"""
    from arabic_reshaper import reshape
    return get_display(reshape(txt))

def create_compact_ticket(user, consommation, logo_path=None):
    """إنشاء تذكرة مضغوطة بالعربية مع تصميم أنيق"""

    elements = []
    ticket_width = 18.5 * cm
    ticket_number = f"#{user.numero_3adad}-{consommation.mois.strftime('%Y%m')}"

    # --- Styles communs ---
    style_ar_label = ParagraphStyle('LabelAr', fontName='Amiri', fontSize=9,
                                    alignment=TA_RIGHT, textColor=colors.Color(0.15, 0.25, 0.45))
    style_ar_value = ParagraphStyle('ValueAr', fontName='Amiri', fontSize=9,
                                    alignment=TA_RIGHT, textColor=colors.black)
    style_number = ParagraphStyle('ValueNum', fontName='DejaVuSans', fontSize=9,
                                   alignment=TA_CENTER, textColor=colors.black)

    # --- En-tête ---
    if logo_path and os.path.exists(logo_path):
        logo = Image(logo_path, width=10 * mm, height=10 * mm)
    else:
        logo = ""

    header_data = [[
        Paragraph(ticket_number, ParagraphStyle('TicketNumber', fontName='DejaVuSans',
                                                fontSize=7, alignment=TA_LEFT,
                                                textColor=colors.grey)),
        Paragraph(ar_text(" فاتورة استهلاك المياه"),
                  ParagraphStyle('Title', fontName='Amiri', fontSize=12,
                                 alignment=TA_CENTER, textColor=colors.Color(0.1, 0.2, 0.6))),
        logo
    ]]
    header_table = Table(header_data, colWidths=[4 * cm, 10 * cm, 4.5 * cm])
    header_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.Color(0.93, 0.96, 1)),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.Color(0.1, 0.2, 0.5)),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3 * mm),
        ('TOPPADDING', (0, 0), (-1, -1), 3 * mm),
        ('LINEBELOW', (0, 0), (-1, -1), 1, colors.Color(0.15, 0.35, 0.65)),
    ]))

    # --- Données principales ---
    consumption_volume = consommation.cons_actuel - consommation.cons_dernier
    month_year = consommation.mois.strftime("%Y/%m")

    main_data = [
        [Paragraph(month_year, style_number), Paragraph(ar_text("الشهر"), style_ar_label),
         Paragraph(ar_text(user.nom), style_ar_value), Paragraph(ar_text("المستخدم"), style_ar_label)],



        [Paragraph(f"{reshape_ar('طن')}{consumption_volume:.2f} ", style_number), Paragraph(ar_text("الاستهلاك"), style_ar_label),
         Paragraph(str(user.numero_3adad), style_number), Paragraph(ar_text("رقم العداد"), style_ar_label)],



        [Paragraph(f"{consommation.cons_actuel:.0f}", style_number), Paragraph(ar_text("القراءة الحالية"), style_ar_label),
         Paragraph(f"{consommation.cons_dernier:.0f}", style_number), Paragraph(ar_text("القراءة السابقة"), style_ar_label)
         ]
    ]
    main_table = Table(main_data, colWidths=[4.6 * cm, 4.6 * cm, 4.6 * cm, 4.7 * cm])
    main_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.whitesmoke),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.Color(0.7, 0.8, 0.9)),
        ('RIGHTPADDING', (0, 0), (-1, -1), 2 * mm),
        ('LEFTPADDING', (0, 0), (-1, -1), 2 * mm),
    ]))

    # --- Montant ---
    amount_data = [[
        Paragraph(f"{consommation.prix:.2f} {reshape_ar('درهم')}",
                  ParagraphStyle('Amount', fontName='DejaVuSans', fontSize=12, alignment=TA_CENTER,
                                 textColor=colors.white)),
        Paragraph(ar_text("المبلغ المستحق"),
                  ParagraphStyle('AmountLabel', fontName='Amiri', fontSize=10, alignment=TA_CENTER,
                                 textColor=colors.white))
    ]]
    amount_table = Table(amount_data, colWidths=[9.25 * cm, 9.25 * cm])
    amount_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.Color(0.1, 0.5, 0.2)),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3 * mm),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3 * mm),
    ]))

    # --- Pied ---
    footer_data = [[
        Paragraph(ar_text("شكراً لاستخدامكم خدماتنا 💧"),
                  ParagraphStyle('Footer', fontName='Amiri', fontSize=8,
                                 alignment=TA_CENTER, textColor=colors.grey))
    ]]
    footer_table = Table(footer_data, colWidths=[ticket_width])
    footer_table.setStyle(TableStyle([
        ('TOPPADDING', (0, 0), (-1, -1), 2 * mm),
    ]))

    # --- Assemblage ---
    ticket_content = [[header_table], [main_table], [amount_table], [footer_table]]
    ticket_table = Table(ticket_content, colWidths=[ticket_width])
    ticket_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 1.5, colors.Color(0.2, 0.4, 0.7)),
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
    ]))

    elements.append(ticket_table)
    elements.append(Spacer(1, 3 * mm))

    return KeepTogether(elements)

def create_title_page_modern(consommations, month_name):
    """إنشاء صفحة العنوان بتصميم حديث"""
    elements = []

    # إحصائيات
    total_users = consommations.count()
    total_amount = sum(c.prix for c in consommations)
    total_consumption = sum(c.cons_actuel - c.cons_dernier for c in consommations)
    special_tariff_count = sum(1 for c in consommations if c.user.tarif_special)
    avg_consumption = total_consumption / total_users if total_users > 0 else 0
    avg_bill = total_amount / total_users if total_users > 0 else 0

    # العنوان الرئيسي
    title_data = [[
        Paragraph(reshape_ar(f"📋 تقرير فواتير المياه - شهر {month_name}"),
                  ParagraphStyle('MainTitle', fontName='Amiri', fontSize=24, alignment=TA_CENTER,
                                 textColor=colors.white))
    ]]

    title_table = Table(title_data, colWidths=[17 * cm])
    title_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.Color(0.15, 0.35, 0.65)),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 20),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 20),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
        ('BOX', (0, 0), (-1, -1), 2, colors.Color(0.1, 0.25, 0.5)),
    ]))

    # مسافة فارغة كبيرة
    spacer_data = [[""]]
    spacer_table = Table(spacer_data, colWidths=[17 * cm], rowHeights=[3 * cm])
    spacer_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    # بيانات الإحصائيات
    stats_data = [
        [Paragraph(reshape_ar("📊 الإحصائيات الرئيسية"),
                   ParagraphStyle('StatsHeader', fontName='Amiri', fontSize=18, alignment=TA_CENTER,
                                  textColor=colors.white)), ""],
        [Paragraph(f"<b>{total_users:,}</b>",
                   ParagraphStyle('StatsValue', fontName='DejaVuSans', fontSize=14, alignment=TA_CENTER)),
         Paragraph(reshape_ar("👥 إجمالي عدد المستخدمين:"),
                   ParagraphStyle('StatsLabel', fontName='Amiri', fontSize=14, alignment=TA_RIGHT)),
         ],
        [Paragraph(f"{reshape_ar('طن')} <b>{total_consumption:,.2f}</b> ",
                   ParagraphStyle('StatsValue', fontName='DejaVuSans', fontSize=14, alignment=TA_CENTER)),
         Paragraph(reshape_ar("💧 إجمالي الاستهلاك:"),
                   ParagraphStyle('StatsLabel', fontName='Amiri', fontSize=14, alignment=TA_RIGHT)),
         ],
        [Paragraph(f"{reshape_ar('درهم')} <b>{total_amount:,.2f}</b> ",
                   ParagraphStyle('StatsValue', fontName='DejaVuSans', fontSize=14, alignment=TA_CENTER)),
         Paragraph(reshape_ar("💰 إجمالي المبالغ:"),
                   ParagraphStyle('StatsLabel', fontName='Amiri', fontSize=14, alignment=TA_RIGHT)),
         ],
        [Paragraph(f"{reshape_ar('طن/مستخدم')} <b>{avg_consumption:.2f}</b> ",
                   ParagraphStyle('StatsValue', fontName='DejaVuSans', fontSize=14, alignment=TA_CENTER)),
         Paragraph(reshape_ar("📊 متوسط الاستهلاك:"),
                   ParagraphStyle('StatsLabel', fontName='Amiri', fontSize=14, alignment=TA_RIGHT)),
         ],
        [Paragraph(f"{reshape_ar('درهم/مستخدم')} <b>{avg_bill:.2f}</b> ",
                   ParagraphStyle('StatsValue', fontName='DejaVuSans', fontSize=14, alignment=TA_CENTER)),
         Paragraph(reshape_ar("💵 متوسط الفاتورة:"),
                   ParagraphStyle('StatsLabel', fontName='Amiri', fontSize=14, alignment=TA_RIGHT)),
         ]

    ]

    stats_table = Table(stats_data, colWidths=[11 * cm, 6 * cm])
    stats_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('BACKGROUND', (0, 0), (-1, 0), colors.Color(0.2, 0.6, 0.3)),
        ('BACKGROUND', (0, 1), (-1, -1), colors.Color(0.97, 0.98, 1)),
        ('GRID', (0, 1), (-1, -1), 0.5, colors.Color(0.7, 0.8, 0.9)),
        ('BOX', (0, 0), (-1, -1), 2, colors.Color(0.3, 0.4, 0.8)),
        ('SPAN', (0, 0), (1, 0)),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
    ]))

    # مسافة فارغة أخرى
    spacer2_table = Table(spacer_data, colWidths=[17 * cm], rowHeights=[2 * cm])
    spacer2_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
    ]))

    # معلومات إضافية
    current_date = datetime.now().strftime('%Y/%m/%d - %H:%M')
    footer_data = [[
        Paragraph(
            reshape_ar(f"📅 تاريخ الإنشاء: {current_date}") + "<br/><br/>" +
            reshape_ar(" جمعية اللوز للتنمية الإجتماعية و حمابة اللبيئة ") + "<br/><br/>" +
            reshape_ar(" نخدمكم بكل فخر واعتزاز"),
            ParagraphStyle('FooterInfo', fontName='Amiri', fontSize=13, alignment=TA_CENTER,
                           textColor=colors.Color(0.2, 0.2, 0.2))
        )
    ]]

    footer_table = Table(footer_data, colWidths=[17 * cm])
    footer_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.Color(0.95, 0.97, 1)),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 20),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 20),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('RIGHTPADDING', (0, 0), (-1, -1), 15),
        ('BOX', (0, 0), (-1, -1), 1.5, colors.Color(0.6, 0.7, 0.8)),
    ]))

    # تجميع جميع عناصر الصفحة في جدول واحد مع حدود
    page_content = [
        [title_table],
        [spacer_table],
        [stats_table],
        [spacer2_table],
        [footer_table]
    ]

    # الجدول الرئيسي للصفحة مع الحدود والخلفية
    page_table = Table(page_content, colWidths=[17 * cm])
    page_table.setStyle(TableStyle([
        # الحدود الخارجية والخلفية
        ('BOX', (0, 0), (-1, -1), 3, colors.Color(0.2, 0.4, 0.7)),
        ('BACKGROUND', (0, 0), (-1, -1), colors.white),

        # إزالة الحشوة الداخلية للجدول الرئيسي
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING', (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 0),

        # محاذاة عمودية
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))

    # إضافة مسافة من الأعلى
    elements.append(Spacer(1, 3 * cm))
    elements.append(page_table)

    return elements


def export_monthly_tickets_single_pdf(request, year, month, tickets_per_page=4):
    """
    تصدير جميع تذاكر الشهر في ملف PDF واحد مع إمكانية تحديد عدد التذاكر في كل صفحة
    :param tickets_per_page: عدد التذاكر في كل صفحة (3 أو 5 مثلاً)
    """
    from .models import Utilisateur, Consommation

    # البحث عن جميع الاستهلاكات للشهر المحدد
    target_date = datetime(int(year), int(month), 1).date()
    consommations = Consommation.objects.filter(mois=target_date).select_related('user').order_by('user__numero_3adad')

    if not consommations.exists():
        response = HttpResponse("لا توجد بيانات للشهر المحدد", content_type='text/plain; charset=utf-8')
        return response

    # إعداد الاستجابة
    month_name = target_date.strftime("%Y-%m")
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="فواتير_الماء_{month_name}_{tickets_per_page}تذاكر.pdf"'

    buffer = BytesIO()

    # إنشاء وثيقة PDF بحجم A4
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=8 * mm,
        rightMargin=8 * mm,
        leftMargin=8 * mm,
        bottomMargin=8 * mm
    )

    elements = []
    logo_path = os.path.join(settings.STATIC_ROOT or settings.STATICFILES_DIRS[0], 'images', 'logo.jpg')

    # صفحة العنوان
    title_elements = create_title_page_modern(consommations, month_name)
    elements.extend(title_elements)
    elements.append(PageBreak())

    # متغيرات للتحكم في التذاكر
    current_page_tickets = 0
    consommations_list = list(consommations)
    total_tickets = len(consommations_list)

    # معالجة كل تذكرة
    for i, consommation in enumerate(consommations_list):
        user = consommation.user

        # إنشاء التذكرة المضغوطة
        ticket = create_compact_ticket(user, consommation, logo_path)
        elements.append(ticket)
        current_page_tickets += 1

        # تحديد المسافة بين التذاكر حسب عددها في الصفحة
        if tickets_per_page == 3:
            spacer_height = 8 * mm
        elif tickets_per_page == 4:
            spacer_height = 6 * mm
        elif tickets_per_page == 5:
            spacer_height = 3 * mm
        elif tickets_per_page == 6:
            spacer_height = 1 * mm
        else:
            spacer_height = 6 * mm

        # إضافة مسافة بين التذاكر (إلا إذا كانت آخر تذكرة في الصفحة أو آخر تذكرة عموماً)
        if current_page_tickets < tickets_per_page and (i + 1) < total_tickets:
            elements.append(Spacer(1, spacer_height))

        # إذا وصلنا إلى العدد المحدد من التذاكر في الصفحة، ابدأ صفحة جديدة
        if current_page_tickets == tickets_per_page and (i + 1) < total_tickets:
            elements.append(PageBreak())
            current_page_tickets = 0

    # بناء الوثيقة
    try:
        doc.build(elements)
        pdf = buffer.getvalue()
        buffer.close()
        response.write(pdf)
        return response
    except Exception as e:
        buffer.close()
        return HttpResponse(f"خطأ في إنشاء ملف PDF: {str(e)}", content_type='text/plain; charset=utf-8')


# دالة مساعدة لتصدير مع 5 تذاكر في الصفحة
def export_monthly_tickets_5_per_page(request, year, month):
    """تصدير التذاكر مع 5 تذاكر في كل صفحة"""
    return export_monthly_tickets_single_pdf(request, year, month, tickets_per_page=5)


# دالة مساعدة لتصدير مع 4 تذاكر في الصفحة
def export_monthly_tickets_4_per_page(request, year, month):
    """تصدير التذاكر مع 4 تذاكر في كل صفحة"""
    return export_monthly_tickets_single_pdf(request, year, month, tickets_per_page=4)


def consommation_list(request):
    """عرض قائمة شاملة للمستخدمين مع استهلاكهم الشهري في جدول مصفوفي"""

    # الحصول على الفلاتر من الطلب
    user_filter = request.GET.get('user')
    year_filter = request.GET.get('year')
    search = request.GET.get('search')
    tarif_filter = request.GET.get('tarif')

    # استعلام المستخدمين الأساسي
    users_query = Utilisateur.objects.filter(actif=True)

    # تطبيق الفلاتر
    if user_filter:
        users_query = users_query.filter(id=user_filter)

    if search:
        users_query = users_query.filter(
            Q(nom__icontains=search) |
            Q(numero_3adad__icontains=search)
        )

    if tarif_filter == 'special':
        users_query = users_query.filter(tarif_special=True)
    elif tarif_filter == 'standard':
        users_query = users_query.filter(tarif_special=False)

    users_query = users_query.order_by('numero_3adad')

    # تحديد نطاق الأشهر المطلوب عرضها
    if year_filter:
        target_year = int(year_filter)
    else:
        target_year = datetime.now().year

    # إنشاء قائمة الأشهر للسنة المحددة
    months = []
    arabic_months = [
        'يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
        'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'
    ]

    for month_num in range(1, 13):
        month_date = datetime(target_year, month_num, 1)
        months.append({
            'key': f"{target_year}-{month_num:02d}",
            'month_name': arabic_months[month_num - 1],
            'year': target_year,
            'date': month_date
        })

    # استعلام جميع الاستهلاكات للسنة المحددة
    consumptions_query = Consommation.objects.select_related('user').filter(
        mois__year=target_year,
        user__in=users_query
    )

    # تجميع الاستهلاكات حسب المستخدم والشهر
    consumption_data = {}
    for consumption in consumptions_query:
        user_id = consumption.user.id
        month_key = f"{consumption.mois.year}-{consumption.mois.month:02d}"

        if user_id not in consumption_data:
            consumption_data[user_id] = {}

        # حساب الفئة
        liters = consumption.consommation_liters
        if liters > 50:
            category = 'high'
        elif liters > 20:
            category = 'medium'
        else:
            category = 'low'

        consumption_data[user_id][month_key] = {
            'id': consumption.id,
            'liters': liters,
            'price': consumption.prix,
            'category': category,
            'cons_actuel': consumption.cons_actuel,
            'cons_dernier': consumption.cons_dernier,
            'date': consumption.mois
        }

    # تجهيز بيانات المستخدمين مع استهلاكاتهم
    users_data = []
    total_consumption = 0
    total_amount = Decimal('0.00')
    total_records = 0

    for user in users_query:
        user_consumptions = consumption_data.get(user.id, {})
        latest_consumption = None

        # العثور على آخر استهلاك للمستخدم
        if user_consumptions:
            latest_month = max(user_consumptions.keys())
            latest_consumption_data = user_consumptions[latest_month]
            try:
                latest_consumption = Consommation.objects.get(id=latest_consumption_data['id'])
            except Consommation.DoesNotExist:
                pass

        # حساب الإحصائيات
        user_total_consumption = sum(data['liters'] for data in user_consumptions.values())
        user_total_amount = sum(data['price'] for data in user_consumptions.values())

        total_consumption += user_total_consumption
        total_amount += user_total_amount
        total_records += len(user_consumptions)

        users_data.append({
            'user': user,
            'consumptions': user_consumptions,
            'latest_consumption': latest_consumption,
            'total_consumption': user_total_consumption,
            'total_amount': user_total_amount,
        })

    # الحصول على السنوات المتاحة
    available_years = list(
        Consommation.objects.dates('mois', 'year', order='DESC')
        .values_list('mois__year', flat=True)
        .distinct()
    )

    # إضافة السنة الحالية إذا لم تكن موجودة
    current_year = datetime.now().year
    if current_year not in available_years:
        available_years.insert(0, current_year)

    # السياق المرسل للقالب
    context = {
        'users': users_data,
        'months': months,
        'all_users': Utilisateur.objects.filter(actif=True).order_by('numero_3adad'),
        'available_years': sorted(available_years, reverse=True),
        'current_filters': {
            'user': user_filter,
            'year': year_filter or str(target_year),
            'search': search or '',
            'tarif': tarif_filter or '',
        },
        'total_users': len(users_data),
        'total_consumption': total_consumption,
        'total_amount': total_amount,
        'total_records': total_records,
    }

    return render(request, 'consommations/list.html', context)


def get_user_last_consumption(request, user_id):
    """API للحصول على آخر استهلاك لمستخدم معين"""
    try:
        user = get_object_or_404(Utilisateur, id=user_id, actif=True)
        last_consumption = user.consommations.order_by('-mois').first()

        if last_consumption:
            data = {
                'success': True,
                'cons_actuel': last_consumption.cons_actuel,
                'mois': last_consumption.mois.strftime('%Y-%m-%d'),
                'prix': float(last_consumption.prix)
            }
        else:
            data = {
                'success': True,
                'cons_actuel': 0,
                'mois': None,
                'prix': 0
            }

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


def consommation_stats_api(request):
    """API للإحصائيات السريعة"""
    try:
        year = request.GET.get('year', datetime.now().year)

        stats = Consommation.objects.filter(mois__year=year).aggregate(
            total_consumption=Sum('cons_actuel') - Sum('cons_dernier'),
            total_amount=Sum('prix'),
            total_records=Count('id')
        )

        return JsonResponse({
            'success': True,
            'total_consumption': stats['total_consumption'] or 0,
            'total_amount': float(stats['total_amount'] or 0),
            'total_records': stats['total_records'] or 0,
            'total_users': Utilisateur.objects.filter(actif=True).count()
        })

    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=400)


# Template filter مخصص للبحث في القاموس
from django import template

register = template.Library()


@register.filter
def lookup(dictionary, key):
    """فلتر للبحث في القاموس"""
    if isinstance(dictionary, dict):
        return dictionary.get(key)
    return None


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q, Sum, Count, Avg
from django.core.paginator import Paginator
from datetime import datetime, timedelta
from decimal import Decimal
import json

from .models import Utilisateur, Consommation
from .forms import ConsommationForm


def consommation_create(request):
    """إضافة استهلاك جديد"""
    if request.method == 'POST':
        form = ConsommationForm(request.POST)
        if form.is_valid():
            consumption = form.save()
            messages.success(request, f'تم إضافة استهلاك {consumption.user.nom} بنجاح')
            return redirect('consommations:consommation_list')
    else:
        form = ConsommationForm()

        # إذا تم تمرير user_id في GET، اختر المستخدم مسبقاً
        user_id = request.GET.get('user')
        if user_id:
            try:
                user = Utilisateur.objects.get(id=user_id)
                form.initial['user'] = user
                # اقتراح القراءة الأخيرة كقيمة ابتدائية
                last_consumption = user.get_last_consumption()
                if last_consumption:
                    form.initial['cons_dernier'] = last_consumption.cons_actuel
            except Utilisateur.DoesNotExist:
                pass

    context = {
        'form': form,
        'title': 'إضافة استهلاك جديد'
    }
    return render(request, 'consommations/create.html', context)


def consommation_detail(request, pk):
    """عرض تفاصيل استهلاك معين"""
    consumption = get_object_or_404(Consommation, pk=pk)

    # الحصول على الاستهلاك السابق والتالي لنفس المستخدم
    previous_consumption = Consommation.objects.filter(
        user=consumption.user,
        mois__lt=consumption.mois
    ).order_by('-mois').first()

    next_consumption = Consommation.objects.filter(
        user=consumption.user,
        mois__gt=consumption.mois
    ).order_by('mois').first()

    # حساب إحصائيات المستخدم
    user_stats = {
        'total_consumption': consumption.user.get_total_consumption(),
        'total_amount': consumption.user.get_total_amount_paid(),
        'avg_consumption': consumption.user.get_average_monthly_consumption(),
        'months_count': consumption.user.get_months_count(),
    }

    context = {
        'consumption': consumption,
        'previous_consumption': previous_consumption,
        'next_consumption': next_consumption,
        'user_stats': user_stats,
    }
    return render(request, 'consommations/detail.html', context)


def consommation_update(request, pk):
    """تعديل استهلاك معين"""
    consumption = get_object_or_404(Consommation, pk=pk)

    if request.method == 'POST':
        form = ConsommationForm(request.POST, instance=consumption)
        if form.is_valid():
            updated_consumption = form.save()
            messages.success(request, f'تم تحديث استهلاك {updated_consumption.user.nom} بنجاح')
            return redirect('consommations:consommation_detail', pk=updated_consumption.pk)
    else:
        form = ConsommationForm(instance=consumption)

    context = {
        'form': form,
        'consumption': consumption,
        'title': f'تعديل استهلاك {consumption.user.nom}',
    }
    return render(request, 'consommations/update.html', context)


def consommation_delete(request, pk):
    """صفحة تأكيد حذف الاستهلاك"""
    consumption = get_object_or_404(Consommation, pk=pk)

    if request.method == 'POST':
        user_name = consumption.user.nom
        consumption.delete()
        messages.success(request, f'تم حذف استهلاك {user_name} بنجاح')
        return redirect('consommations:consommation_list')

    context = {
        'consumption': consumption,
    }
    return render(request, 'consommations/delete_confirm.html', context)


def consommation_delete_ajax(request, pk):
    """حذف الاستهلاك عبر AJAX"""
    if request.method == 'POST':
        try:
            consumption = get_object_or_404(Consommation, pk=pk)
            user_name = consumption.user.nom
            consumption.delete()

            return JsonResponse({
                'success': True,
                'message': f'تم حذف استهلاك {user_name} بنجاح'
            })
        except Exception as e:
            return JsonResponse({
                'success': False,
                'message': f'حدث خطأ أثناء الحذف: {str(e)}'
            })

    return JsonResponse({'success': False, 'message': 'طريقة غير مسموحة'})


def export_excel(request):
    """تصدير البيانات إلى Excel"""
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment
        from django.http import HttpResponse

        # إنشاء workbook جديد
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "استهلاك المياه"

        # إعداد الرؤوس
        headers = [
            'المستخدم', 'رقم العداد', 'الشهر', 'القراءة السابقة',
            'القراءة الحالية', 'الاستهلاك (م³)', 'السعر (درهم)', 'نوع التعرفة'
        ]

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="CCCCCC", end_color="CCCCCC", fill_type="solid")
            cell.alignment = Alignment(horizontal="center")

        # الحصول على البيانات
        consumptions = Consommation.objects.select_related('user').order_by('-mois', 'user__nom')

        # كتابة البيانات
        for row, consumption in enumerate(consumptions, 2):
            ws.cell(row=row, column=1, value=consumption.user.nom)
            ws.cell(row=row, column=2, value=consumption.user.numero_3adad)
            ws.cell(row=row, column=3, value=consumption.mois.strftime('%Y-%m'))
            ws.cell(row=row, column=4, value=consumption.cons_dernier)
            ws.cell(row=row, column=5, value=consumption.cons_actuel)
            ws.cell(row=row, column=6, value=consumption.consommation_liters)
            ws.cell(row=row, column=7, value=float(consumption.prix))
            ws.cell(row=row, column=8, value='خاص' if consumption.user.tarif_special else 'عادي')

        # إعداد الاستجابة
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response[
            'Content-Disposition'] = f'attachment; filename=water_consumption_{datetime.now().strftime("%Y%m%d")}.xlsx'

        wb.save(response)
        return response

    except ImportError:
        messages.error(request, 'مكتبة openpyxl غير مثبتة')
        return redirect('consommations:consommation_list')


def consumption_reports(request):
    """صفحة التقارير الرئيسية"""
    # إحصائيات عامة
    total_users = Utilisateur.objects.filter(actif=True).count()
    total_consumptions = Consommation.objects.count()

    # إحصائيات هذا الشهر
    current_month = datetime.now().replace(day=1)
    monthly_stats = Consommation.objects.filter(mois__gte=current_month).aggregate(
        total_consumption=Sum('cons_actuel') - Sum('cons_dernier'),
        total_amount=Sum('prix'),
        count=Count('id')
    )

    # أعلى المستهلكين
    top_consumers = []
    for user in Utilisateur.objects.filter(actif=True)[:10]:
        user_total = user.get_total_consumption()
        if user_total > 0:
            top_consumers.append({
                'user': user,
                'total_consumption': user_total,
                'total_amount': user.get_total_amount_paid()
            })

    top_consumers.sort(key=lambda x: x['total_consumption'], reverse=True)

    context = {
        'total_users': total_users,
        'total_consumptions': total_consumptions,
        'monthly_stats': monthly_stats,
        'top_consumers': top_consumers[:5],
    }

    return render(request, 'consommations/reports.html', context)


def user_detailed_report(request, user_id):
    """تقرير مفصل لمستخدم معين"""
    user = get_object_or_404(Utilisateur, id=user_id)

    # الحصول على جميع استهلاكات المستخدم
    consumptions = user.consommations.order_by('-mois')

    # حساب الإحصائيات
    stats = {
        'total_consumption': user.get_total_consumption(),
        'total_amount': user.get_total_amount_paid(),
        'avg_consumption': user.get_average_monthly_consumption(),
        'months_count': user.get_months_count(),
        'highest_consumption': consumptions.order_by('-cons_actuel').first(),
        'lowest_consumption': consumptions.order_by('cons_actuel').first(),
    }

    # تجميع البيانات حسب السنة
    yearly_data = {}
    for consumption in consumptions:
        year = consumption.mois.year
        if year not in yearly_data:
            yearly_data[year] = {
                'total_consumption': 0,
                'total_amount': Decimal('0.00'),
                'count': 0,
                'months': []
            }

        yearly_data[year]['total_consumption'] += consumption.consommation_liters
        yearly_data[year]['total_amount'] += consumption.prix
        yearly_data[year]['count'] += 1
        yearly_data[year]['months'].append(consumption)

    context = {
        'user': user,
        'consumptions': consumptions,
        'stats': stats,
        'yearly_data': yearly_data,
    }

    return render(request, 'consommations/user_report.html', context)