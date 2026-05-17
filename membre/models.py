from django.db import models

class Douar(models.Model):
    nom = models.CharField(max_length=100)

    def __str__(self):
        return self.nom

class Membre(models.Model):
    nom = models.CharField(max_length=100)
    douar = models.ForeignKey(Douar, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.nom

class Inkhirat(models.Model):
    membre = models.ForeignKey(Membre, on_delete=models.CASCADE)
    annee = models.PositiveIntegerField()
    est_inscrit = models.BooleanField(default=False)

    class Meta:
        unique_together = ('membre', 'annee')


from django.db import models
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from datetime import datetime
from decimal import Decimal


class Utilisateur(models.Model):
    numero_3adad = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Numéro 3adad lma2",
        help_text="Numéro unique du compteur d'eau"
    )
    nom = models.CharField(
        max_length=100,
        verbose_name="Nom",
        help_text="Nom complet de l'utilisateur"
    )
    tarif_special = models.BooleanField(
        default=False,
        verbose_name="Tarif spécial (prix fixe)",
        help_text="Si coché, prix fixe de 10 MAD par mois"
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    actif = models.BooleanField(
        default=True,
        verbose_name="Actif",
        help_text="Utilisateur actif dans le système"
    )

    def __str__(self):
        return f"{self.nom} ({self.numero_3adad})"

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ['nom']

    def get_total_consumption(self):
        """Calcule la consommation totale de l'utilisateur"""
        total = 0
        for consommation in self.consommations.all():
            total += (consommation.cons_actuel - consommation.cons_dernier)
        return total

    def get_total_amount_paid(self):
        """Calcule le montant total payé par l'utilisateur"""
        from django.db.models import Sum
        result = self.consommations.aggregate(Sum('prix'))
        return result['prix__sum'] or Decimal('0.00')

    def get_last_consumption(self):
        """Retourne la dernière consommation enregistrée"""
        return self.consommations.order_by('-mois').first()

    def get_last_consumption_value(self):
        """Retourne la valeur de la dernière consommation (cons_actuel) ou 0 si aucune"""
        last_consumption = self.get_last_consumption()
        if last_consumption:
            return last_consumption.cons_actuel
        return 0

    def get_average_monthly_consumption(self):
        """Calcule la consommation moyenne mensuelle"""
        consumptions = self.consommations.all()
        if not consumptions:
            return 0

        total = sum(c.cons_actuel - c.cons_dernier for c in consumptions)
        return total / len(consumptions)

    def get_months_count(self):
        """Retourne le nombre de mois enregistrés"""
        return self.consommations.count()

    def clean(self):
        """Validation personnalisée"""
        if not self.numero_3adad.strip():
            raise ValidationError({'numero_3adad': 'Le numéro du compteur ne peut pas être vide.'})

        if not self.nom.strip():
            raise ValidationError({'nom': 'Le nom ne peut pas être vide.'})


class Consommation(models.Model):
    user = models.ForeignKey(
        Utilisateur,
        on_delete=models.CASCADE,
        related_name='consommations',
        verbose_name="Utilisateur"
    )
    mois = models.DateField(
        verbose_name="Mois",
        help_text="Mois de la consommation (format: YYYY-MM-DD)"
    )
    cons_actuel = models.FloatField(
        verbose_name="Consommation actuelle (L)",
        validators=[MinValueValidator(0)],
        help_text="Relevé actuel du compteur en litres"
    )
    cons_dernier = models.FloatField(
        verbose_name="Consommation précédente (L)",
        validators=[MinValueValidator(0)],
        help_text="Relevé précédent du compteur en litres"
    )
    prix = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Prix (MAD)",
        blank=True,
        help_text="Prix calculé automatiquement selon le tarif"
    )
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date d'enregistrement"
    )
    date_modification = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification"
    )

    def clean(self):
        """Validation personnalisée"""
        if self.cons_actuel < self.cons_dernier:
            raise ValidationError({
                'cons_actuel': 'La consommation actuelle ne peut pas être inférieure à la consommation précédente.'
            })


    def save(self, *args, **kwargs):
        """Calcul automatique du prix selon le type de tarif"""
        # Validation avant sauvegarde
        self.full_clean()

        # Calcul de la consommation
        consommation_liters = self.cons_actuel - self.cons_dernier

        if self.user.tarif_special:
            # Prix fixe pour les utilisateurs avec tarif spécial
            if consommation_liters <=5:
                self.prix = Decimal(consommation_liters * 10)
            else:
                self.prix = Decimal(str(5*10 + (consommation_liters - 5)*15 +10))
        else:
            # Formule standard modifiée :
            if consommation_liters <= 5:
                prix_calcule = consommation_liters * 10 + 10
            else:
                prix_calcule = 5 * 10 + (consommation_liters - 5) * 15 + 10

            self.prix = Decimal(str(prix_calcule))

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Consommation {self.user.nom} - {self.mois.strftime('%Y-%m')}"

    @property
    def consommation_liters(self):
        """Retourne la consommation en litres pour ce mois"""
        return self.cons_actuel - self.cons_dernier

    @property
    def consommation_category(self):
        """Catégorise la consommation (faible, moyenne, élevée)"""
        consumption = self.consommation_liters
        if consumption > 50:
            return 'high'
        elif consumption > 20:
            return 'medium'
        else:
            return 'low'

    def get_consumption_category_display(self):
        """Retourne le libellé de la catégorie de consommation"""
        category_map = {
            'high': 'Élevée',
            'medium': 'Moyenne',
            'low': 'Faible'
        }
        return category_map.get(self.consommation_category, 'Inconnue')

    class Meta:
        verbose_name = "Consommation"
        verbose_name_plural = "Consommations"
        unique_together = ['user', 'mois']  # Un utilisateur ne peut avoir qu'une consommation par mois
        ordering = ['-mois', 'user__nom']





# Fonctions utilitaires pour les statistiques
def get_monthly_statistics():
    """Retourne les statistiques mensuelles globales"""
    from django.db.models import Sum, Avg, Count
    from django.db.models.functions import TruncMonth

    return Consommation.objects.annotate(
        month=TruncMonth('mois')
    ).values('month').annotate(
        total_users=Count('user', distinct=True),
        total_consumption=Sum('cons_actuel') - Sum('cons_dernier'),
        total_revenue=Sum('prix'),
        avg_consumption=Avg('cons_actuel') - Avg('cons_dernier')
    ).order_by('-month')


def get_top_consumers(limit=10):
    """Retourne les plus gros consommateurs"""
    from django.db.models import Sum, Count

    return Utilisateur.objects.annotate(
        total_consumption=Sum('consommations__cons_actuel') - Sum('consommations__cons_dernier'),
        total_spent=Sum('consommations__prix'),
        months_count=Count('consommations')
    ).filter(
        total_consumption__isnull=False
    ).order_by('-total_consumption')[:limit]


def get_users_without_consumption():
    """Retourne les utilisateurs sans consommation enregistrée"""
    return Utilisateur.objects.filter(consommations__isnull=True, actif=True)

