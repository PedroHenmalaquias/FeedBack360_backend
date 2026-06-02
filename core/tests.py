"""
Testes para a API de Feedback 360°.
Execute com: pdm run python manage.py test core.tests
"""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from core.models import Feedback, Team

User = get_user_model()


class TeamModelTest(TestCase):
    """Testes para o modelo Team."""

    def setUp(self):
        """Configura dados para o teste."""
        self.user1 = User.objects.create_user(
            email='user1@test.com',
            password='pass123',
            name='User 1'
        )
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            password='pass123',
            name='User 2'
        )
        self.team = Team.objects.create(
            name='Test Team',
            description='A test team'
        )
        self.team.members.add(self.user1, self.user2)

    def test_team_creation(self):
        """Testa se um team foi criado corretamente."""
        self.assertEqual(self.team.name, 'Test Team')
        self.assertEqual(self.team.members.count(), 2)

    def test_team_str_representation(self):
        """Testa a representação em string do team."""
        self.assertEqual(str(self.team), 'Test Team')

    def test_team_add_member(self):
        """Testa adicionar um membro ao time."""
        user3 = User.objects.create_user(
            email='user3@test.com',
            password='pass123',
            name='User 3'
        )
        self.team.members.add(user3)
        self.assertEqual(self.team.members.count(), 3)

    def test_team_remove_member(self):
        """Testa remover um membro do time."""
        self.team.members.remove(self.user1)
        self.assertEqual(self.team.members.count(), 1)
        self.assertNotIn(self.user1, self.team.members.all())


class FeedbackModelTest(TestCase):
    """Testes para o modelo Feedback."""

    def setUp(self):
        """Configura dados para o teste."""
        self.user1 = User.objects.create_user(
            email='user1@test.com',
            password='pass123',
            name='User 1'
        )
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            password='pass123',
            name='User 2'
        )
        self.team = Team.objects.create(
            name='Test Team',
            description='A test team'
        )
        self.team.members.add(self.user1, self.user2)
        self.feedback = Feedback.objects.create(
            team=self.team,
            evaluated_user=self.user2,
            collaboration_rating=5,
            communication_rating=4,
            delivery_rating=5,
            feedback_text='Great work!'
        )

    def test_feedback_creation(self):
        """Testa se um feedback foi criado corretamente."""
        self.assertEqual(self.feedback.collaboration_rating, 5)
        self.assertEqual(self.feedback.evaluated_user, self.user2)
        self.assertEqual(self.feedback.team, self.team)

    def test_feedback_no_evaluator_field(self):
        """Testa que o feedback não tem campo de avaliador."""
        # Isso garante o anonimato
        feedback_fields = [f.name for f in Feedback._meta.get_fields()]
        self.assertNotIn('evaluator', feedback_fields)
        self.assertNotIn('evaluator_user', feedback_fields)
        self.assertNotIn('author', feedback_fields)

    def test_feedback_rating_constraints(self):
        """Testa as validações das notas."""
        # Deve aceitar valores de 1 a 5
        for rating in range(1, 6):
            feedback = Feedback(
                team=self.team,
                evaluated_user=self.user2,
                collaboration_rating=rating,
                communication_rating=rating,
                delivery_rating=rating,
                feedback_text='Test'
            )
            feedback.full_clean()  # Deve passar

        # Deve rejeitar valores fora do intervalo
        with self.assertRaises(Exception):
            feedback = Feedback(
                team=self.team,
                evaluated_user=self.user2,
                collaboration_rating=6,  # Inválido
                communication_rating=5,
                delivery_rating=5,
                feedback_text='Test'
            )
            feedback.full_clean()


class TeamAPITest(TestCase):
    """Testes para os endpoints de Team."""

    def setUp(self):
        """Configura dados para o teste."""
        self.client = APIClient()
        self.admin_user = User.objects.create_superuser(
            email='admin@test.com',
            password='pass123'
        )
        self.regular_user = User.objects.create_user(
            email='user@test.com',
            password='pass123',
            name='Regular User'
        )
        self.team = Team.objects.create(
            name='Test Team',
            description='A test team'
        )
        self.team.members.add(self.admin_user, self.regular_user)

    def test_list_teams_requires_authentication(self):
        """Testa que listar teams requer autenticação."""
        response = self.client.get('/api/times/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_list_teams_authenticated(self):
        """Testa listar teams autenticado."""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get('/api/times/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_team_requires_admin(self):
        """Testa que criar time requer permissão de admin."""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.post('/api/times/', {
            'name': 'New Team',
            'description': 'A new team'
        })
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_team_as_admin(self):
        """Testa criar time como admin."""
        self.client.force_authenticate(user=self.admin_user)
        response = self.client.post('/api/times/', {
            'name': 'New Team',
            'description': 'A new team',
            'member_ids': [self.regular_user.id]
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'New Team')

    def test_team_members_action(self):
        """Testa a action team_members."""
        self.client.force_authenticate(user=self.regular_user)
        response = self.client.get(f'/api/times/{self.team.id}/team_members/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Deve excluir o usuário autenticado
        member_ids = [m['id'] for m in response.data['members']]
        self.assertNotIn(self.regular_user.id, member_ids)


class FeedbackAPITest(TestCase):
    """Testes para os endpoints de Feedback."""

    def setUp(self):
        """Configura dados para o teste."""
        self.client = APIClient()
        self.user1 = User.objects.create_user(
            email='user1@test.com',
            password='pass123',
            name='User 1'
        )
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            password='pass123',
            name='User 2'
        )
        self.team = Team.objects.create(
            name='Test Team',
            description='A test team'
        )
        self.team.members.add(self.user1, self.user2)

    def test_create_feedback_requires_authentication(self):
        """Testa que criar feedback requer autenticação."""
        response = self.client.post('/api/feedbacks/', {
            'team': self.team.id,
            'evaluated_user': self.user2.id,
            'collaboration_rating': 5,
            'communication_rating': 5,
            'delivery_rating': 5,
            'feedback_text': 'Great!'
        })
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_feedback_success(self):
        """Testa criar feedback com sucesso."""
        self.client.force_authenticate(user=self.user1)
        response = self.client.post('/api/feedbacks/', {
            'team': self.team.id,
            'evaluated_user': self.user2.id,
            'collaboration_rating': 5,
            'communication_rating': 4,
            'delivery_rating': 5,
            'feedback_text': 'Excellent work!'
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Feedback.objects.count(), 1)

    def test_create_feedback_self_evaluation_fails(self):
        """Testa que auto-avaliação falha."""
        self.client.force_authenticate(user=self.user1)
        response = self.client.post('/api/feedbacks/', {
            'team': self.team.id,
            'evaluated_user': self.user1.id,  # Mesmo usuário
            'collaboration_rating': 5,
            'communication_rating': 5,
            'delivery_rating': 5,
            'feedback_text': 'Self evaluation!'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_create_feedback_user_not_in_team_fails(self):
        """Testa que feedback falha se usuário não é membro."""
        user3 = User.objects.create_user(
            email='user3@test.com',
            password='pass123',
            name='User 3'
        )
        self.client.force_authenticate(user=user3)
        response = self.client.post('/api/feedbacks/', {
            'team': self.team.id,
            'evaluated_user': self.user2.id,
            'collaboration_rating': 5,
            'communication_rating': 5,
            'delivery_rating': 5,
            'feedback_text': 'Feedback from outside'
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_feedbacks_regular_user_sees_own(self):
        """Testa que usuário comum vê apenas seus feedbacks."""
        # Criar 2 feedbacks
        Feedback.objects.create(
            team=self.team,
            evaluated_user=self.user2,
            collaboration_rating=5,
            communication_rating=5,
            delivery_rating=5,
            feedback_text='For user2'
        )
        Feedback.objects.create(
            team=self.team,
            evaluated_user=self.user1,
            collaboration_rating=4,
            communication_rating=4,
            delivery_rating=4,
            feedback_text='For user1'
        )
        # user1 deve ver apenas 1 (o que ele recebeu)
        self.client.force_authenticate(user=self.user1)
        response = self.client.get('/api/feedbacks/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

    def test_my_feedbacks_action(self):
        """Testa a action my_feedbacks."""
        # Criar feedbacks para user2
        Feedback.objects.create(
            team=self.team,
            evaluated_user=self.user2,
            collaboration_rating=5,
            communication_rating=4,
            delivery_rating=5,
            feedback_text='Feedback 1'
        )
        Feedback.objects.create(
            team=self.team,
            evaluated_user=self.user2,
            collaboration_rating=4,
            communication_rating=4,
            delivery_rating=4,
            feedback_text='Feedback 2'
        )
        self.client.force_authenticate(user=self.user2)
        response = self.client.get('/api/feedbacks/my_feedbacks/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total_feedbacks_received'], 2)
        # Verifica que tem médias
        self.assertIn('average_ratings', response.data)
        self.assertEqual(response.data['average_ratings']['collaboration'], 4.5)


class AnonymityTest(TestCase):
    """Testes específicos para garantir anonimato."""

    def setUp(self):
        """Configura dados para o teste."""
        self.user1 = User.objects.create_user(
            email='user1@test.com',
            password='pass123',
            name='User 1'
        )
        self.user2 = User.objects.create_user(
            email='user2@test.com',
            password='pass123',
            name='User 2'
        )
        self.team = Team.objects.create(name='Test Team')
        self.team.members.add(self.user1, self.user2)

    def test_feedback_has_no_evaluator_info(self):
        """Testa que feedback não contém informações do avaliador."""
        feedback = Feedback.objects.create(
            team=self.team,
            evaluated_user=self.user2,
            collaboration_rating=5,
            communication_rating=5,
            delivery_rating=5,
            feedback_text='Anonymous feedback'
        )
        # Serializar e verificar que não há informações do avaliador
        from core.serializers.team import FeedbackSerializer
        serializer = FeedbackSerializer(feedback)
        data = serializer.data
        # Não deve ter campos de avaliador
        self.assertNotIn('evaluator', data)
        self.assertNotIn('created_by', data)
        self.assertNotIn('author', data)

    def test_cannot_trace_feedback_to_evaluator(self):
        """Testa que não é possível rastrear o feedback ao avaliador."""
        # Criar 10 feedbacks para o mesmo usuário de 2 usuários diferentes
        for i in range(5):
            Feedback.objects.create(
                team=self.team,
                evaluated_user=self.user2,
                collaboration_rating=5,
                communication_rating=5,
                delivery_rating=5,
                feedback_text=f'Feedback {i}'
            )
        # Buscar feedbacks
        feedbacks = Feedback.objects.filter(evaluated_user=self.user2)
        # Não deve haver forma de descobrir quem criou
        for feedback in feedbacks:
            with self.assertRaises(AttributeError):
                _ = feedback.evaluator_user
