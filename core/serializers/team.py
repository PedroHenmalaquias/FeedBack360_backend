"""
Serializers para Times e Feedbacks.
"""

from django.contrib.auth import get_user_model
from rest_framework import serializers

from core.models import Feedback, Team
from core.serializers.user import UserSerializer

User = get_user_model()


class TeamSerializer(serializers.ModelSerializer):
    """Serializer para o modelo Team."""

    members = UserSerializer(many=True, read_only=True)
    member_ids = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(),
        many=True,
        write_only=True,
        required=False,
        help_text='IDs dos usuários a adicionar ao time (apenas admin)',
    )

    class Meta:
        model = Team
        fields = [
            'id',
            'name',
            'description',
            'members',
            'member_ids',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['id', 'members', 'created_at', 'updated_at']

    def create(self, validated_data):
        """Cria um novo time."""
        member_ids = validated_data.pop('member_ids', [])
        team = Team.objects.create(**validated_data)
        if member_ids:
            team.members.set(member_ids)
        return team

    def update(self, instance, validated_data):
        """Atualiza um time existente."""
        member_ids = validated_data.pop('member_ids', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        if member_ids is not None:
            instance.members.set(member_ids)
        return instance


class FeedbackSerializer(serializers.ModelSerializer):
    """
    Serializer para Feedback (Avaliação Anônima).

    IMPORTANTE: Este serializer NÃO inclui informação do avaliador.
    A validação do avaliador é feita em tempo de criação.
    """

    evaluated_user_name = serializers.CharField(
        source='evaluated_user.name',
        read_only=True,
        help_text='Nome do usuário avaliado',
    )
    evaluated_user_email = serializers.CharField(
        source='evaluated_user.email',
        read_only=True,
        help_text='Email do usuário avaliado',
    )
    team_name = serializers.CharField(
        source='team.name',
        read_only=True,
        help_text='Nome do time',
    )

    class Meta:
        model = Feedback
        fields = [
            'id',
            'team',
            'team_name',
            'evaluated_user',
            'evaluated_user_name',
            'evaluated_user_email',
            'collaboration_rating',
            'communication_rating',
            'delivery_rating',
            'feedback_text',
            'created_at',
        ]
        read_only_fields = [
            'id',
            'team_name',
            'evaluated_user_name',
            'evaluated_user_email',
            'created_at',
        ]

    def validate(self, data):
        """
        Valida se:
        1. O usuário avaliado faz parte do time informado.
        2. O usuário que está realizando a avaliação (request.user) também faz parte do time.
        3. O usuário não está tentando avaliar a si mesmo.
        """
        team = data.get('team')
        evaluated_user = data.get('evaluated_user')
        request = self.context.get('request')

        if not request:
            raise serializers.ValidationError('Request context não fornecido.')

        evaluator = request.user

        # Validação 1: Usuário avaliado faz parte do time?
        if not team.members.filter(id=evaluated_user.id).exists():
            raise serializers.ValidationError(
                {'evaluated_user': 'O usuário avaliado não faz parte do time informado.'}
            )

        # Validação 2: Avaliador faz parte do time?
        if not team.members.filter(id=evaluator.id).exists():
            raise serializers.ValidationError(
                {'team': 'Você não é membro deste time e, portanto, não pode fazer avaliações nele.'}
            )

        # Validação 3: Usuário não pode avaliar a si mesmo?
        if evaluator.id == evaluated_user.id:
            raise serializers.ValidationError('Você não pode fazer uma avaliação de si mesmo.')

        return data

    def create(self, validated_data):
        """
        Cria um novo feedback sem armazenar informação do avaliador.
        O anonimato é garantido aqui.
        """
        # Apenas cria o feedback com os dados validados
        # O request.user (avaliador) não é salvo em nenhum lugar
        feedback = Feedback.objects.create(**validated_data)
        return feedback
