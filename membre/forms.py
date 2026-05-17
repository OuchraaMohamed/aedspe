from django import forms
from django.core.exceptions import ValidationError
from datetime import datetime, date
from .models import Utilisateur, Consommation


class ConsommationForm(forms.ModelForm):
    """نموذج إضافة وتعديل الاستهلاك"""

    class Meta:
        model = Consommation
        fields = ['user', 'mois', 'cons_dernier', 'cons_actuel']
        widgets = {
            'user': forms.Select(attrs={
                'class': 'form-select',
                'required': True
            }),
            'mois': forms.DateInput(attrs={
                'type': 'date',
                'class': 'form-control',
                'required': True
            }),
            'cons_dernier': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'القراءة السابقة بالمتر المكعب',
                'required': True
            }),
            'cons_actuel': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': 'القراءة الحالية بالمتر المكعب',
                'required': True
            }),
        }
        labels = {
            'user': 'المستخدم',
            'mois': 'شهر الاستهلاك',
            'cons_dernier': 'القراءة السابقة (م³)',
            'cons_actuel': 'القراءة الحالية (م³)',
        }
        help_texts = {
            'user': 'اختر المستخدم المراد إضافة استهلاك له',
            'mois': 'اختر الشهر والسنة للاستهلاك',
            'cons_dernier': 'أدخل القراءة السابقة للعداد بالمتر المكعب',
            'cons_actuel': 'أدخل القراءة الحالية للعداد بالمتر المكعب',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # تحديد خيارات المستخدمين النشطين فقط
        self.fields['user'].queryset = Utilisateur.objects.filter(actif=True).order_by('nom')

        # إضافة خيار فارغ للمستخدم
        self.fields['user'].empty_label = "-- اختر المستخدم --"

        # إذا كان هناك مستخدم واحد فقط، اختره تلقائياً
        active_users = self.fields['user'].queryset
        if active_users.count() == 1:
            self.fields['user'].initial = active_users.first()

    def clean_mois(self):
        """التحقق من صحة التاريخ"""
        mois = self.cleaned_data.get('mois')

        if mois:
            # منع إدخال تاريخ مستقبلي
            if mois > date.today():
                raise ValidationError('لا يمكن إدخال تاريخ مستقبلي')

            # تحويل إلى أول يوم في الشهر
            mois = mois.replace(day=1)

        return mois

    def clean_cons_actuel(self):
        """التحقق من القراءة الحالية"""
        cons_actuel = self.cleaned_data.get('cons_actuel')

        if cons_actuel is not None and cons_actuel < 0:
            raise ValidationError('القراءة الحالية لا يمكن أن تكون سالبة')

        return cons_actuel

    def clean_cons_dernier(self):
        """التحقق من القراءة السابقة"""
        cons_dernier = self.cleaned_data.get('cons_dernier')

        if cons_dernier is not None and cons_dernier < 0:
            raise ValidationError('القراءة السابقة لا يمكن أن تكون سالبة')

        return cons_dernier

    def clean(self):
        """التحقق من صحة البيانات مجتمعة"""
        cleaned_data = super().clean()
        user = cleaned_data.get('user')
        mois = cleaned_data.get('mois')
        cons_actuel = cleaned_data.get('cons_actuel')
        cons_dernier = cleaned_data.get('cons_dernier')

        # التحقق من أن القراءة الحالية أكبر من السابقة
        if cons_actuel is not None and cons_dernier is not None:
            if cons_actuel < cons_dernier:
                raise ValidationError('القراءة الحالية يجب أن تكون أكبر من أو تساوي القراءة السابقة')

        # التحقق من عدم وجود استهلاك مسجل لنفس المستخدم في نفس الشهر
        if user and mois:
            existing_consumption = Consommation.objects.filter(
                user=user,
                mois=mois
            )

            # في حالة التعديل، استثني السجل الحالي
            if self.instance.pk:
                existing_consumption = existing_consumption.exclude(pk=self.instance.pk)

            if existing_consumption.exists():
                raise ValidationError(
                    f'يوجد بالفعل استهلاك مسجل للمستخدم {user.nom} في شهر {mois.strftime("%Y-%m")}'
                )

        # اقتراح القراءة السابقة من آخر استهلاك
        if user and not cons_dernier and not self.instance.pk:
            last_consumption = user.get_last_consumption()
            if last_consumption:
                cleaned_data['cons_dernier'] = last_consumption.cons_actuel

        return cleaned_data


class FilterConsommationForm(forms.Form):
    """نموذج فلترة قائمة الاستهلاك"""

    user = forms.ModelChoiceField(
        queryset=Utilisateur.objects.filter(actif=True).order_by('nom'),
        empty_label="جميع المستخدمين",
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    year = forms.ChoiceField(
        choices=[],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    month = forms.ChoiceField(
        choices=[
            ('', 'جميع الأشهر'),
            ('1', 'يناير'), ('2', 'فبراير'), ('3', 'مارس'), ('4', 'أبريل'),
            ('5', 'مايو'), ('6', 'يونيو'), ('7', 'يوليو'), ('8', 'أغسطس'),
            ('9', 'سبتمبر'), ('10', 'أكتوبر'), ('11', 'نوفمبر'), ('12', 'ديسمبر')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    search = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'البحث بالاسم أو رقم العداد...'
        })
    )

    tarif_type = forms.ChoiceField(
        choices=[
            ('', 'جميع أنواع التعرفة'),
            ('special', 'تعرفة خاصة'),
            ('standard', 'تعرفة عادية')
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # تحديد خيارات السنوات المتاحة
        years = Consommation.objects.dates('mois', 'year', order='DESC')
        year_choices = [('', 'جميع السنوات')]
        year_choices.extend([(year.year, year.year) for year in years])

        # إضافة السنة الحالية إذا لم تكن موجودة
        current_year = datetime.now().year
        if not any(choice[0] == current_year for choice in year_choices[1:]):
            year_choices.insert(1, (current_year, current_year))

        self.fields['year'].choices = year_choices


class UserForm(forms.ModelForm):
    """نموذج إضافة وتعديل المستخدمين"""

    class Meta:
        model = Utilisateur
        fields = ['numero_3adad', 'nom', 'tarif_special', 'actif']
        widgets = {
            'numero_3adad': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'رقم العداد الفريد',
                'required': True
            }),
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'الاسم الكامل للمستخدم',
                'required': True
            }),
            'tarif_special': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
            'actif': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'numero_3adad': 'رقم العداد',
            'nom': 'الاسم',
            'tarif_special': 'تعرفة خاصة (10 درهم شهرياً)',
            'actif': 'مستخدم نشط',
        }
        help_texts = {
            'numero_3adad': 'رقم العداد يجب أن يكون فريداً',
            'nom': 'أدخل الاسم الكامل للمستخدم',
            'tarif_special': 'فعّل هذا الخيار للمستخدمين ذوي التعرفة الخاصة',
            'actif': 'إلغ تفعيل هذا الخيار لإيقاف المستخدم مؤقتاً',
        }

    def clean_numero_3adad(self):
        """التحقق من رقم العداد"""
        numero = self.cleaned_data.get('numero_3adad', '').strip()

        if not numero:
            raise ValidationError('رقم العداد مطلوب')

        # التحقق من عدم وجود رقم عداد مشابه
        existing = Utilisateur.objects.filter(numero_3adad=numero)
        if self.instance.pk:
            existing = existing.exclude(pk=self.instance.pk)

        if existing.exists():
            raise ValidationError('رقم العداد مستخدم من قبل مستخدم آخر')

        return numero

    def clean_nom(self):
        """التحقق من الاسم"""
        nom = self.cleaned_data.get('nom', '').strip()

        if not nom:
            raise ValidationError('الاسم مطلوب')

        if len(nom) < 2:
            raise ValidationError('الاسم يجب أن يحتوي على حرفين على الأقل')

        return nom