"""
Script de teste para a API de Feedback 360°.
Este script demonstra como usar a API.
"""

import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'app.settings')
django.setup()

from django.contrib.auth import get_user_model
from core.models import Feedback, Team

User = get_user_model()


def limpar_dados():
    """Limpa todos os times e feedbacks do banco de dados."""
    print("Limpando dados antigos...")
    Feedback.objects.all().delete()
    Team.objects.all().delete()
    print("✓ Dados antigos removidos\n")


def criar_usuarios_teste():
    """Cria usuários para teste."""
    print("Criando usuários de teste...")
    usuarios = []
    
    # Verifica se já existem
    usuarios_emails = ['dev1@test.com', 'dev2@test.com', 'dev3@test.com', 'dev4@test.com']
    
    for email in usuarios_emails:
        user, created = User.objects.get_or_create(
            email=email,
            defaults={'name': email.split('@')[0].capitalize(), 'is_active': True}
        )
        usuarios.append(user)
        status = "Criado" if created else "Já existia"
        print(f"  ✓ {email} - {status}")
    
    print()
    return usuarios


def criar_times(usuarios):
    """Cria times de teste."""
    print("Criando times...")
    
    team1 = Team.objects.create(
        name="Squad Backend",
        description="Responsável pela API e lógica de negócio"
    )
    team1.members.add(*usuarios[:3])  # Dev1, Dev2, Dev3
    print(f"  ✓ {team1.name} criado com {team1.members.count()} membros")
    
    team2 = Team.objects.create(
        name="Squad Frontend",
        description="Responsável pela interface do usuário"
    )
    team2.members.add(*usuarios[1:])  # Dev2, Dev3, Dev4
    print(f"  ✓ {team2.name} criado com {team2.members.count()} membros")
    
    print()
    return team1, team2


def criar_feedbacks(team, usuarios):
    """Cria feedbacks de teste."""
    print(f"Criando feedbacks para o time '{team.name}'...")
    
    # Dev1 avalia Dev2
    feedback1 = Feedback.objects.create(
        team=team,
        evaluated_user=usuarios[1],
        collaboration_rating=5,
        communication_rating=4,
        delivery_rating=5,
        feedback_text="Dev2 é excelente em colaboração e entrega consistente. Apenas poderia melhorar a comunicação em algumas ocasiões."
    )
    print(f"  ✓ Feedback 1 criado: {usuarios[0].name} → {usuarios[1].name}")
    
    # Dev3 avalia Dev2
    feedback2 = Feedback.objects.create(
        team=team,
        evaluated_user=usuarios[1],
        collaboration_rating=4,
        communication_rating=5,
        delivery_rating=4,
        feedback_text="Dev2 comunica muito bem. Ótimo membro do time!"
    )
    print(f"  ✓ Feedback 2 criado: {usuarios[2].name} → {usuarios[1].name}")
    
    # Dev2 avalia Dev1
    feedback3 = Feedback.objects.create(
        team=team,
        evaluated_user=usuarios[0],
        collaboration_rating=4,
        communication_rating=4,
        delivery_rating=5,
        feedback_text="Dev1 entrega com qualidade e é muito dedicado."
    )
    print(f"  ✓ Feedback 3 criado: {usuarios[1].name} → {usuarios[0].name}")
    
    print()
    return [feedback1, feedback2, feedback3]


def exibir_resumo_feedbacks(usuario, team):
    """Exibe um resumo dos feedbacks recebidos por um usuário."""
    feedbacks = Feedback.objects.filter(
        evaluated_user=usuario,
        team=team
    )
    
    if not feedbacks.exists():
        print(f"  {usuario.name} não tem feedbacks neste time.\n")
        return
    
    # Calcula médias
    from django.db.models import Avg
    averages = feedbacks.aggregate(
        avg_collab=Avg('collaboration_rating'),
        avg_comm=Avg('communication_rating'),
        avg_delivery=Avg('delivery_rating'),
    )
    
    print(f"\n📊 Resumo de Feedbacks para {usuario.name}:")
    print(f"   Time: {team.name}")
    print(f"   Total de feedbacks recebidos: {feedbacks.count()}")
    print(f"   Notas médias:")
    print(f"     • Colaboração: {averages['avg_collab']:.2f} ⭐")
    print(f"     • Comunicação: {averages['avg_comm']:.2f} ⭐")
    print(f"     • Entrega: {averages['avg_delivery']:.2f} ⭐")
    
    print(f"\n   Feedbacks recebidos:")
    for i, feedback in enumerate(feedbacks, 1):
        print(f"     {i}. {feedback.feedback_text[:60]}...")
    print()


def main():
    """Função principal."""
    print("=" * 70)
    print("TESTE DA API DE FEEDBACK 360°")
    print("=" * 70)
    print()
    
    # Limpa dados antigos
    limpar_dados()
    
    # Cria usuários
    usuarios = criar_usuarios_teste()
    
    # Cria times
    team1, team2 = criar_times(usuarios)
    
    # Cria feedbacks
    feedbacks_team1 = criar_feedbacks(team1, usuarios)
    
    print("=" * 70)
    print("RESUMO DOS DADOS CRIADOS")
    print("=" * 70)
    print()
    
    # Exibe resumo para Dev2 no Squad Backend
    exibir_resumo_feedbacks(usuarios[1], team1)
    
    # Exibe resumo para Dev1 no Squad Backend
    exibir_resumo_feedbacks(usuarios[0], team1)
    
    print("=" * 70)
    print("✓ TESTE CONCLUÍDO COM SUCESSO!")
    print("=" * 70)
    print()
    print("Próximas etapas:")
    print("  1. Execute o servidor: pdm run python manage.py runserver")
    print("  2. Obtenha um token: POST /api/token/")
    print("  3. Teste os endpoints na documentação: GET /api/doc/")
    print()


if __name__ == '__main__':
    main()
