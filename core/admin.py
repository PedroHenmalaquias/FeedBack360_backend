"""
Django admin customization.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.utils.translation import gettext_lazy as _

from core import models


class UserAdmin(BaseUserAdmin):
    """Define the admin pages for users."""

    ordering = ('id',)
    list_display = ('email', 'name')
    search_fields = ('email', 'name', 'groups__name')
    fieldsets = (
        (None, {'fields': ('email', 'password')}),
        (_('Personal Info'), {'fields': ('name',)}),
        (
            _('Permissions'),
            {
                'fields': (
                    'is_active',
                    'is_staff',
                    'is_superuser',
                )
            },
        ),
        (_('Important dates'), {'fields': ('last_login',)}),
        (_('Groups'), {'fields': ('groups',)}),
        (_('User Permissions'), {'fields': ('user_permissions',)}),
    )
    readonly_fields = ['last_login']
    add_fieldsets = (
        (
            None,
            {
                'classes': ('wide',),
                'fields': (
                    'email',
                    'password1',
                    'password2',
                    'name',
                    'is_active',
                    'is_staff',
                    'is_superuser',
                ),
            },
        ),
    )


class TeamAdmin(admin.ModelAdmin):
    """Define the admin pages for teams."""

    list_display = ('name', 'description', 'member_count', 'created_at')
    search_fields = ('name', 'description')
    filter_horizontal = ('members',)
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        (None, {'fields': ('name', 'description')}),
        (_('Members'), {'fields': ('members',)}),
        (_('Timestamps'), {'fields': ('created_at', 'updated_at'), 'classes': ('collapse',)}),
    )

    def member_count(self, obj):
        """Exibe a quantidade de membros do time."""
        return obj.members.count()
    member_count.short_description = 'Membros'


class FeedbackAdmin(admin.ModelAdmin):
    """Define the admin pages for feedbacks."""

    list_display = ('id', 'team', 'evaluated_user', 'avg_rating', 'created_at')
    list_filter = ('team', 'created_at')
    search_fields = ('team__name', 'evaluated_user__email', 'evaluated_user__name')
    readonly_fields = ('created_at', 'avg_rating')

    def get_fieldsets(self, request, obj=None):
        """Customiza fieldsets baseado se é add ou change."""
        fieldsets = (
            (_('Context'), {'fields': ('team', 'evaluated_user')}),
            (
                _('Ratings'),
                {
                    'fields': (
                        'collaboration_rating',
                        'communication_rating',
                        'delivery_rating',
                    )
                },
            ),
            (_('Feedback'), {'fields': ('feedback_text',)}),
            (_('Timestamps'), {'fields': ('created_at',), 'classes': ('collapse',)}),
        )
        # Se está editando (obj existe), adiciona avg_rating
        if obj:
            fieldsets = (
                (_('Context'), {'fields': ('team', 'evaluated_user')}),
                (
                    _('Ratings'),
                    {
                        'fields': (
                            'collaboration_rating',
                            'communication_rating',
                            'delivery_rating',
                            'avg_rating',
                        )
                    },
                ),
                (_('Feedback'), {'fields': ('feedback_text',)}),
                (_('Timestamps'), {'fields': ('created_at',), 'classes': ('collapse',)}),
            )
        return fieldsets

    def avg_rating(self, obj):
        """Calcula a média das notas."""
        # Verifica se os campos de notas existem e não são None
        if (
            obj.collaboration_rating is None
            or obj.communication_rating is None
            or obj.delivery_rating is None
        ):
            return '-'
        avg = (
            obj.collaboration_rating
            + obj.communication_rating
            + obj.delivery_rating
        ) / 3
        return f'{avg:.2f}'
    avg_rating.short_description = 'Média de Notas'


admin.site.register(models.User, UserAdmin)
admin.site.register(models.Team, TeamAdmin)
admin.site.register(models.Feedback, FeedbackAdmin)
