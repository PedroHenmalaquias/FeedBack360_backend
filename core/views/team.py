"""
Views para Times e Feedbacks.
"""

from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from core.models import Feedback, Team, User
from core.serializers.team import FeedbackSerializer, TeamSerializer


class TeamViewSet(ModelViewSet):
    """
    ViewSet para gerenciamento de Times.

    - Listagem: Aberta para usuários autenticados.
    - Criação, Atualização, Deleção: Apenas para administradores.
    - Ações customizadas: Gerenciar membros e listar membros do time.
    """

    queryset = Team.objects.all().prefetch_related('members')
    serializer_class = TeamSerializer
    permission_classes = [IsAuthenticated]

    def get_permissions(self):
        """
        Define permissões diferenciadas por ação.
        """
        if self.action in ['list', 'retrieve', 'team_members']:
            permission_classes = [IsAuthenticated]
        elif self.action in ['create', 'update', 'partial_update', 'destroy', 'manage_members']:
            permission_classes = [IsAdminUser]
        else:
            permission_classes = [IsAuthenticated]
        return [permission() for permission in permission_classes]

    @extend_schema(
        summary='Listar Times',
        description='Lista todos os times. Requer autenticação.',
        responses={200: TeamSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        """Lista todos os times."""
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary='Detalhes do Time',
        description='Retorna detalhes de um time específico.',
        responses={200: TeamSerializer},
    )
    def retrieve(self, request, *args, **kwargs):
        """Retorna detalhes de um time específico."""
        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        summary='Criar Time',
        description='Cria um novo time. Requer permissões de administrador.',
        request=TeamSerializer,
        responses={201: TeamSerializer},
    )
    def create(self, request, *args, **kwargs):
        """Cria um novo time (apenas admin)."""
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary='Atualizar Time',
        description='Atualiza informações de um time. Requer permissões de administrador.',
        request=TeamSerializer,
        responses={200: TeamSerializer},
    )
    def update(self, request, *args, **kwargs):
        """Atualiza um time (apenas admin)."""
        return super().update(request, *args, **kwargs)

    @extend_schema(
        summary='Deletar Time',
        description='Deleta um time. Requer permissões de administrador.',
        responses={204: None},
    )
    def destroy(self, request, *args, **kwargs):
        """Deleta um time (apenas admin)."""
        return super().destroy(request, *args, **kwargs)

    @extend_schema(
        summary='Listar membros do time',
        description='Lista membros do time, excluindo o usuário autenticado.',
        responses={200: {'type': 'object', 'properties': {
            'members': {'type': 'array', 'items': {'type': 'object'}},
            'total_members': {'type': 'integer'},
        }}},
    )
    @action(detail=True, methods=['get'], permission_classes=[IsAuthenticated])
    def team_members(self, request, pk=None):
        """
        Retorna os membros do time, excluindo o usuário autenticado.
        Isso é útil para a tela de avaliação, onde o usuário precisa avaliar outros membros.
        """
        team = self.get_object()

        # Obtém os membros do time excluindo o usuário autenticado
        members = team.members.exclude(id=request.user.id)

        from core.serializers.user import UserSerializer
        serializer = UserSerializer(members, many=True)

        return Response(
            {
                'team_id': team.id,
                'team_name': team.name,
                'members': serializer.data,
                'total_members': members.count(),
            },
            status=status.HTTP_200_OK,
        )

    @extend_schema(
        summary='Gerenciar membros do time',
        description='Adiciona ou remove membros do time. Requer permissões de administrador.',
        request={'type': 'object', 'properties': {
            'action': {'type': 'string', 'enum': ['add', 'remove']},
            'user_ids': {'type': 'array', 'items': {'type': 'integer'}},
        }},
        responses={200: {'type': 'object', 'properties': {
            'message': {'type': 'string'},
            'team': TeamSerializer,
        }}},
    )
    @action(detail=True, methods=['post'], permission_classes=[IsAdminUser])
    def manage_members(self, request, pk=None):
        """
        Adiciona ou remove usuários do time.
        Action: 'add' ou 'remove'
        user_ids: Lista de IDs dos usuários
        """
        team = self.get_object()
        action_type = request.data.get('action')
        user_ids = request.data.get('user_ids', [])

        if action_type not in ['add', 'remove']:
            return Response(
                {'error': "Ação deve ser 'add' ou 'remove'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not user_ids:
            return Response(
                {'error': 'user_ids é obrigatório e deve conter pelo menos um ID.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Valida se todos os user_ids existem
        users = User.objects.filter(id__in=user_ids)
        if users.count() != len(user_ids):
            invalid_ids = set(user_ids) - set(users.values_list('id', flat=True))
            return Response(
                {'error': f'Usuários com IDs inválidos: {invalid_ids}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if action_type == 'add':
            team.members.add(*users)
            message = f'{users.count()} usuário(s) adicionado(s) ao time.'
        else:  # remove
            team.members.remove(*users)
            message = f'{users.count()} usuário(s) removido(s) do time.'

        serializer = TeamSerializer(team)
        return Response(
            {
                'message': message,
                'team': serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class FeedbackViewSet(ModelViewSet):
    """
    ViewSet para gerenciamento de Feedbacks (Avaliações Anônimas 360°).

    - Criação: Aberta para usuários autenticados que fazem parte do time.
    - Listagem: Admins veem todos; usuários veem apenas feedbacks que receberam.
    - Atualização/Deleção: Não permitidas (avaliações são imutáveis).
    """

    queryset = Feedback.objects.all()
    serializer_class = FeedbackSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'post', 'head', 'options']  # Não permite PUT, PATCH, DELETE

    def get_queryset(self):
        """
        Filtra feedbacks de acordo com a permissão do usuário.
        - Admins: Veem todos os feedbacks.
        - Usuários comuns: Veem apenas feedbacks que receberam.
        """
        if self.request.user.is_staff:
            return Feedback.objects.all()
        else:
            return Feedback.objects.filter(evaluated_user=self.request.user)

    @extend_schema(
        summary='Listar Feedbacks',
        description='Lista feedbacks. Admins veem todos; usuários veem apenas feedbacks recebidos.',
        responses={200: FeedbackSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        """Lista feedbacks de acordo com a permissão do usuário."""
        return super().list(request, *args, **kwargs)

    @extend_schema(
        summary='Detalhes do Feedback',
        description='Retorna detalhes de um feedback específico.',
        responses={200: FeedbackSerializer},
    )
    def retrieve(self, request, *args, **kwargs):
        """Retorna detalhes de um feedback específico."""
        feedback = self.get_object()

        # Verifica se o usuário tem permissão de ver este feedback
        if not request.user.is_staff and feedback.evaluated_user != request.user:
            return Response(
                {'error': 'Você não tem permissão para ver este feedback.'},
                status=status.HTTP_403_FORBIDDEN,
            )

        return super().retrieve(request, *args, **kwargs)

    @extend_schema(
        summary='Criar Feedback',
        description='''
        Cria um novo feedback anônimo. O avaliador é validado no backend mas não é armazenado.
        
        Validações:
        - O usuário autenticado deve fazer parte do time.
        - O usuário avaliado deve fazer parte do time.
        - O avaliador não pode ser o mesmo que o avaliado.
        ''',
        request=FeedbackSerializer,
        responses={201: FeedbackSerializer},
    )
    def create(self, request, *args, **kwargs):
        """Cria um novo feedback (anônimo)."""
        return super().create(request, *args, **kwargs)

    @extend_schema(
        summary='Resumo de Feedbacks Recebidos',
        description='Retorna um resumo de feedbacks recebidos pelo usuário autenticado.',
        responses={200: {'type': 'object', 'properties': {
            'user_name': {'type': 'string'},
            'total_feedbacks_received': {'type': 'integer'},
            'average_ratings': {'type': 'object', 'properties': {
                'collaboration': {'type': 'number'},
                'communication': {'type': 'number'},
                'delivery': {'type': 'number'},
            }},
            'feedbacks': {'type': 'array', 'items': {'type': 'object'}},
        }}},
    )
    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def my_feedbacks(self, request):
        """
        Retorna um resumo de feedbacks recebidos pelo usuário autenticado,
        incluindo médias das notas e lista de feedbacks.
        """
        user = request.user
        feedbacks = Feedback.objects.filter(evaluated_user=user)

        if not feedbacks.exists():
            return Response(
                {
                    'user_name': user.name or user.email,
                    'total_feedbacks_received': 0,
                    'average_ratings': {
                        'collaboration': 0,
                        'communication': 0,
                        'delivery': 0,
                    },
                    'feedbacks': [],
                },
                status=status.HTTP_200_OK,
            )

        # Calcula médias
        from django.db.models import Avg
        averages = feedbacks.aggregate(
            avg_collaboration=Avg('collaboration_rating'),
            avg_communication=Avg('communication_rating'),
            avg_delivery=Avg('delivery_rating'),
        )

        serializer = FeedbackSerializer(feedbacks, many=True)

        return Response(
            {
                'user_name': user.name or user.email,
                'total_feedbacks_received': feedbacks.count(),
                'average_ratings': {
                    'collaboration': round(averages['avg_collaboration'] or 0, 2),
                    'communication': round(averages['avg_communication'] or 0, 2),
                    'delivery': round(averages['avg_delivery'] or 0, 2),
                },
                'feedbacks': serializer.data,
            },
            status=status.HTTP_200_OK,
        )
