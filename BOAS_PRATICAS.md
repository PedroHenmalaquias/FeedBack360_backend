# Guia de Boas Práticas - Feedback 360°

## 🎯 Arquitetura

```
core/
├── models/
│   ├── user.py          # User model (existente)
│   └── team.py          # Team e Feedback models (novo)
├── serializers/
│   ├── user.py          # User serializers (existente)
│   └── team.py          # Team e Feedback serializers (novo)
├── views/
│   ├── user.py          # User views (existente)
│   ├── token.py         # Auth views (existente)
│   └── team.py          # Team e Feedback views (novo)
├── admin.py             # Django admin (atualizado)
└── migrations/
    └── 0006_team_feedback.py
```

---

## 🔐 Segurança: Como Mantém o Anonimato?

### A Cadeia de Validação

```python
# 1. No Serializer (team.py)
def validate(self, data):
    evaluator = request.user  # Obtido mas não armazenado
    # Apenas validação
    if not team.members.filter(id=evaluator.id).exists():
        raise ValidationError(...)
    return data

def create(self, validated_data):
    # ⚠️ IMPORTANTE: request.user NÃO é salvo aqui
    feedback = Feedback.objects.create(**validated_data)
    return feedback

# 2. No Modelo (team.py)
class Feedback(models.Model):
    team = models.ForeignKey(...)          # ✓ Armazenado
    evaluated_user = models.ForeignKey(...) # ✓ Armazenado
    collaboration_rating = ...              # ✓ Armazenado
    communication_rating = ...              # ✓ Armazenado
    delivery_rating = ...                   # ✓ Armazenado
    feedback_text = ...                     # ✓ Armazenado
    # ❌ SEM campo de evaluator/author!
```

### Por Que Isso Funciona?

1. **Sem FK para o avaliador** no modelo
2. **Sem UUID ou identificador único** do feedback por avaliador
3. **Validação é feita apenas em tempo de criação**
4. **Após salvar, é impossível rastrear a origem**

---

## 📋 Padrão de Desenvolvimento

### Criar um Novo Endpoint

1. **Adicione o método no ViewSet:**
```python
@action(detail=True, methods=['get'], permission_classes=[...])
def my_custom_action(self, request, pk=None):
    # Sua lógica aqui
    return Response(...)
```

2. **A rota é gerada automaticamente:**
```
GET /api/feedbacks/{id}/my_custom_action/
```

### Adicionar Permissões

```python
def get_permissions(self):
    if self.action in ['list', 'retrieve']:
        permission_classes = [IsAuthenticated]
    elif self.action in ['create', 'update']:
        permission_classes = [IsAdminUser]
    return [permission() for permission in permission_classes]
```

### Adicionar Filtros e Ordenação

```python
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

class TeamViewSet(ModelViewSet):
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['created_at']
    search_fields = ['name', 'description']
    ordering_fields = ['created_at', 'name']
    ordering = ['-created_at']
```

---

## 🧪 Testes Recomendados

### Teste de Validação de Anonimato

```python
# Criar um feedback
feedback = Feedback.objects.create(
    team=team,
    evaluated_user=user2,
    collaboration_rating=5,
    communication_rating=5,
    delivery_rating=5,
    feedback_text="Teste"
)

# Verificar que não há campo de avaliador
assert not hasattr(feedback, 'evaluator_user')
assert not hasattr(feedback, 'author_id')

# Não deve ser possível descobrir quem avaliou
feedbacks = Feedback.objects.filter(evaluated_user=user2)
for fb in feedbacks:
    # Nenhuma forma de saber quem criou
    assert fb.evaluated_user != fb.evaluator  # AttributeError esperado
```

### Teste de Permissões

```python
# Usuário comum não pode criar times
client.force_authenticate(user=regular_user)
response = client.post('/api/times/', {...})
assert response.status_code == 403  # Forbidden

# Admin pode criar times
client.force_authenticate(user=admin_user)
response = client.post('/api/times/', {...})
assert response.status_code == 201  # Created
```

---

## 🚨 Erros Comuns e Soluções

### ❌ Problema: Adicionar um campo `evaluator` ao Feedback

```python
# NÃO FAÇA ISSO!
class Feedback(models.Model):
    evaluator = models.ForeignKey(User, ...)  # ❌ QUEBRA O ANONIMATO
```

**Solução:** Use validação apenas em tempo de criação, não em modelo.

### ❌ Problema: Armazenar informações do avaliador em histórico

```python
# NÃO FAÇA ISSO!
def create(self, validated_data):
    validated_data['created_by'] = self.context['request'].user
    feedback = Feedback.objects.create(**validated_data)
```

**Solução:** Valide mas não armazene:

```python
# FAÇA ASSIM!
def create(self, validated_data):
    # Validação já foi feita no validate()
    feedback = Feedback.objects.create(**validated_data)
    # request.user é usado apenas para validação, não é salvo
```

### ❌ Problema: Logs revelando o avaliador

```python
# NÃO FAÇA ISSO!
logger.info(f"User {request.user.id} created feedback for {evaluated_user.id}")
```

**Solução:** Não registre informações que identifiquem o avaliador:

```python
# FAÇA ASSIM!
logger.info(f"Feedback created for user {evaluated_user.id} in team {team.id}")
```

---

## 📊 Consultas Úteis

### Obter Feedbacks Recebidos por um Usuário

```python
user_feedbacks = Feedback.objects.filter(evaluated_user=user)
# Sem revelar quem avaliou
```

### Obter Média de Notas

```python
from django.db.models import Avg

averages = Feedback.objects\
    .filter(evaluated_user=user, team=team)\
    .aggregate(
        avg_collaboration=Avg('collaboration_rating'),
        avg_communication=Avg('communication_rating'),
        avg_delivery=Avg('delivery_rating'),
    )
```

### Listar Membros de um Time

```python
team_members = team.members.all()
```

### Listar Times de um Usuário

```python
user_teams = user.teams.all()
```

---

## 🔄 Migração de Dados

Se precisar adicionar um novo campo ao Feedback:

```bash
# 1. Modifique o modelo
class Feedback(models.Model):
    novo_campo = models.CharField(...)

# 2. Crie a migração
pdm run python manage.py makemigrations

# 3. Revise a migração (verifique se está correta)
cat core/migrations/000X_*.py

# 4. Aplique a migração
pdm run python manage.py migrate
```

---

## 📈 Performance

### Queries Otimizadas

```python
# ❌ N+1 queries
feedbacks = Feedback.objects.all()
for feedback in feedbacks:
    print(feedback.team.name)  # Query por feedback

# ✅ Otimizado com select_related
feedbacks = Feedback.objects.select_related('team', 'evaluated_user')
for feedback in feedbacks:
    print(feedback.team.name)  # Sem query adicional
```

### Índices Recomendados

```python
class Feedback(models.Model):
    class Meta:
        indexes = [
            models.Index(fields=['evaluated_user', 'created_at']),
            models.Index(fields=['team', 'evaluated_user']),
        ]
```

---

## 🔍 Monitoramento

### Logs Estruturados

```python
import logging

logger = logging.getLogger(__name__)

def create_feedback(...):
    logger.info(
        "Feedback created",
        extra={
            'team_id': team.id,
            'evaluated_user_id': evaluated_user.id,
            'avg_rating': (col + comm + deliv) / 3,
        }
    )
```

### Métricas Úteis

- Total de feedbacks por período
- Média de notas por time
- Distribuição de avaliações (1-5)
- Taxa de participação (% de membros que avaliaram)

---

## 📚 Referências Django/DRF

- [DRF Viewsets](https://www.django-rest-framework.org/api-guide/viewsets/)
- [DRF Permissions](https://www.django-rest-framework.org/api-guide/permissions/)
- [Django Models](https://docs.djangoproject.com/en/stable/topics/db/models/)
- [Django Queries](https://docs.djangoproject.com/en/stable/topics/db/queries/)

---

## 💾 Backup e Restauração

```bash
# Backup do banco de dados
pdm run python manage.py dumpdata > backup.json

# Restauração
pdm run python manage.py loaddata backup.json

# Backup apenas de um app
pdm run python manage.py dumpdata core > core_backup.json
```

---

## 🚀 Deploy

### Antes de publicar:

1. ✅ Execute os testes
2. ✅ Revise as migrations
3. ✅ Limpe dados de teste
4. ✅ Configure variáveis de ambiente
5. ✅ Execute `python manage.py check --deploy`

```bash
# Verificação final
pdm run python manage.py check --deploy

# Coleta arquivos estáticos
pdm run python manage.py collectstatic --noinput

# Executa migrations
pdm run python manage.py migrate
```

---

**Última Atualização**: 2 de junho de 2026
