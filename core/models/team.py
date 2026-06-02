"""
Models para Teams e Feedbacks do sistema de avaliação 360°.
"""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _


class Team(models.Model):
    """
    Modelo de Time (Equipe).
    Representa um grupo de usuários que podem se avaliar mutuamente.
    """

    name = models.CharField(
        max_length=255,
        verbose_name=_('Nome do Time'),
        help_text=_('Nome único e descritivo do time'),
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name=_('Descrição'),
        help_text=_('Descrição detalhada do time e seus objetivos'),
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='teams',
        verbose_name=_('Membros do Time'),
        help_text=_('Usuários que fazem parte deste time'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Data de Criação'),
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name=_('Data de Atualização'),
    )

    class Meta:
        """Meta options for the model."""

        verbose_name = 'Time'
        verbose_name_plural = 'Times'
        ordering = ['-created_at']

    def __str__(self):
        return self.name


class Feedback(models.Model):
    """
    Modelo de Feedback (Avaliação Anônima 360°).

    IMPORTANTE: Este modelo NÃO contém nenhuma FK ou identificador do avaliador.
    A validação de pertencimento do avaliador ao time é feita no serializer/view.
    O anonimato é garantido não armazenando nenhuma informação sobre quem avalou.
    """

    RATING_CHOICES = [(i, str(i)) for i in range(1, 6)]

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name='feedbacks',
        verbose_name=_('Time'),
        help_text=_('Time no qual a avaliação foi realizada'),
    )
    evaluated_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='received_feedbacks',
        verbose_name=_('Usuário Avaliado'),
        help_text=_('Usuário que está recebendo a avaliação'),
    )
    collaboration_rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        choices=RATING_CHOICES,
        verbose_name=_('Nota: Colaboração'),
        help_text=_('Avaliação de colaboração (1-5)'),
    )
    communication_rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        choices=RATING_CHOICES,
        verbose_name=_('Nota: Comunicação'),
        help_text=_('Avaliação de comunicação (1-5)'),
    )
    delivery_rating = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        choices=RATING_CHOICES,
        verbose_name=_('Nota: Entrega'),
        help_text=_('Avaliação de entrega/cumprimento de prazos (1-5)'),
    )
    feedback_text = models.TextField(
        verbose_name=_('Feedback Descritivo'),
        help_text=_('Comentário qualitativo sobre o desempenho'),
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name=_('Data de Criação'),
    )

    class Meta:
        """Meta options for the model."""

        verbose_name = 'Feedback'
        verbose_name_plural = 'Feedbacks'
        ordering = ['-created_at']
        # Garante que um usuário possa receber múltiplos feedbacks, mas não há duplicação de feedback
        # A validação de "um feedback por avaliador" seria feita em nível de aplicação se necessário

    def __str__(self):
        return f'Feedback para {self.evaluated_user.name or self.evaluated_user.email} no time {self.team.name}'
