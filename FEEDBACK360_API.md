# Documentação da API de Feedback 360°

## Visão Geral

Este documento descreve os endpoints da API de Feedback 360° implementada com Django REST Framework.

## Autenticação

Todos os endpoints (exceto registro e obtenção de token) requerem autenticação JWT.

### Obter Token JWT

```bash
POST /api/token/
Content-Type: application/json

{
  "email": "usuario@example.com",
  "password": "senha123"
}

Response (201):
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

### Refresh Token

```bash
POST /api/token/refresh/
Content-Type: application/json

{
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}

Response (200):
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}
```

---

## Times (Teams)

### 1. Listar Todos os Times

```bash
GET /api/times/
Authorization: Bearer <ACCESS_TOKEN>

Response (200):
{
  "count": 2,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "name": "Time de Desenvolvimento",
      "description": "Responsável pelo backend",
      "members": [
        {"id": 1, "email": "dev1@example.com", "name": "Dev 1", ...},
        {"id": 2, "email": "dev2@example.com", "name": "Dev 2", ...}
      ],
      "created_at": "2026-06-02T10:30:00Z",
      "updated_at": "2026-06-02T10:30:00Z"
    }
  ]
}
```

### 2. Detalhes de um Time Específico

```bash
GET /api/times/{id}/
Authorization: Bearer <ACCESS_TOKEN>

Response (200):
{
  "id": 1,
  "name": "Time de Desenvolvimento",
  "description": "Responsável pelo backend",
  "members": [...],
  "created_at": "2026-06-02T10:30:00Z",
  "updated_at": "2026-06-02T10:30:00Z"
}
```

### 3. Criar um Novo Time (Admin Only)

```bash
POST /api/times/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "name": "Novo Time",
  "description": "Descrição do novo time",
  "member_ids": [1, 2, 3]
}

Response (201):
{
  "id": 3,
  "name": "Novo Time",
  "description": "Descrição do novo time",
  "members": [...],
  "created_at": "2026-06-02T15:00:00Z",
  "updated_at": "2026-06-02T15:00:00Z"
}
```

### 4. Atualizar um Time (Admin Only)

```bash
PUT /api/times/{id}/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "name": "Time Atualizado",
  "description": "Descrição atualizada",
  "member_ids": [1, 2, 3, 4]
}

Response (200):
{
  "id": 1,
  "name": "Time Atualizado",
  "description": "Descrição atualizada",
  "members": [...],
  "created_at": "2026-06-02T10:30:00Z",
  "updated_at": "2026-06-02T16:00:00Z"
}
```

### 5. Deletar um Time (Admin Only)

```bash
DELETE /api/times/{id}/
Authorization: Bearer <ACCESS_TOKEN>

Response (204): No Content
```

### 6. Listar Membros do Time (Excluindo Usuário Logado)

```bash
GET /api/times/{id}/team_members/
Authorization: Bearer <ACCESS_TOKEN>

Response (200):
{
  "team_id": 1,
  "team_name": "Time de Desenvolvimento",
  "members": [
    {
      "id": 2,
      "email": "outro@example.com",
      "name": "Outro Membro",
      "is_active": true,
      "is_staff": false,
      ...
    }
  ],
  "total_members": 1
}
```

### 7. Gerenciar Membros do Time (Admin Only)

#### Adicionar membros:

```bash
POST /api/times/{id}/manage_members/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "action": "add",
  "user_ids": [4, 5]
}

Response (200):
{
  "message": "2 usuário(s) adicionado(s) ao time.",
  "team": {
    "id": 1,
    "name": "Time de Desenvolvimento",
    "members": [...],
    ...
  }
}
```

#### Remover membros:

```bash
POST /api/times/{id}/manage_members/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "action": "remove",
  "user_ids": [4]
}

Response (200):
{
  "message": "1 usuário(s) removido(s) do time.",
  "team": {
    "id": 1,
    "name": "Time de Desenvolvimento",
    "members": [...],
    ...
  }
}
```

---

## Feedbacks (Avaliações Anônimas)

### 1. Criar Feedback (Anônimo)

**IMPORTANTE:** O avaliador (request.user) é validado mas NÃO é armazenado no banco de dados.

```bash
POST /api/feedbacks/
Authorization: Bearer <ACCESS_TOKEN>
Content-Type: application/json

{
  "team": 1,
  "evaluated_user": 2,
  "collaboration_rating": 4,
  "communication_rating": 5,
  "delivery_rating": 4,
  "feedback_text": "Excelente colaboração e comunicação. Poderia melhorar na entrega de tarefas complexas."
}

Response (201):
{
  "id": 1,
  "team": 1,
  "team_name": "Time de Desenvolvimento",
  "evaluated_user": 2,
  "evaluated_user_name": "Dev 2",
  "evaluated_user_email": "dev2@example.com",
  "collaboration_rating": 4,
  "communication_rating": 5,
  "delivery_rating": 4,
  "feedback_text": "Excelente colaboração e comunicação. Poderia melhorar na entrega de tarefas complexas.",
  "created_at": "2026-06-02T17:00:00Z"
}
```

**Validações:**
- O avaliador deve fazer parte do time.
- O usuário avaliado deve fazer parte do time.
- O avaliador não pode ser o mesmo que o avaliado.
- As notas devem estar entre 1 e 5.

### 2. Listar Feedbacks

#### Para Admins (lista todos os feedbacks):

```bash
GET /api/feedbacks/
Authorization: Bearer <ADMIN_TOKEN>

Response (200):
{
  "count": 5,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "team": 1,
      "team_name": "Time de Desenvolvimento",
      "evaluated_user": 2,
      "evaluated_user_name": "Dev 2",
      "evaluated_user_email": "dev2@example.com",
      "collaboration_rating": 4,
      "communication_rating": 5,
      "delivery_rating": 4,
      "feedback_text": "...",
      "created_at": "2026-06-02T17:00:00Z"
    }
  ]
}
```

#### Para Usuários Comuns (lista feedbacks que recebeu):

```bash
GET /api/feedbacks/
Authorization: Bearer <USER_TOKEN>

Response (200):
{
  "count": 3,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 1,
      "team": 1,
      "team_name": "Time de Desenvolvimento",
      "evaluated_user": 2,
      "evaluated_user_name": "Dev 2",
      "evaluated_user_email": "dev2@example.com",
      "collaboration_rating": 4,
      "communication_rating": 5,
      "delivery_rating": 4,
      "feedback_text": "...",
      "created_at": "2026-06-02T17:00:00Z"
    }
  ]
}
```

### 3. Detalhes de um Feedback

```bash
GET /api/feedbacks/{id}/
Authorization: Bearer <ACCESS_TOKEN>

Response (200):
{
  "id": 1,
  "team": 1,
  "team_name": "Time de Desenvolvimento",
  "evaluated_user": 2,
  "evaluated_user_name": "Dev 2",
  "evaluated_user_email": "dev2@example.com",
  "collaboration_rating": 4,
  "communication_rating": 5,
  "delivery_rating": 4,
  "feedback_text": "Excelente colaboração...",
  "created_at": "2026-06-02T17:00:00Z"
}
```

**Permissão:**
- Admins podem ver qualquer feedback.
- Usuários comuns podem ver apenas feedbacks que receberam.

### 4. Meus Feedbacks (Resumo)

Retorna um resumo dos feedbacks recebidos pelo usuário autenticado, incluindo médias.

```bash
GET /api/feedbacks/my_feedbacks/
Authorization: Bearer <ACCESS_TOKEN>

Response (200):
{
  "user_name": "Dev 2",
  "total_feedbacks_received": 3,
  "average_ratings": {
    "collaboration": 4.33,
    "communication": 4.67,
    "delivery": 4.0
  },
  "feedbacks": [
    {
      "id": 1,
      "team": 1,
      "team_name": "Time de Desenvolvimento",
      "evaluated_user": 2,
      "evaluated_user_name": "Dev 2",
      "evaluated_user_email": "dev2@example.com",
      "collaboration_rating": 4,
      "communication_rating": 5,
      "delivery_rating": 4,
      "feedback_text": "...",
      "created_at": "2026-06-02T17:00:00Z"
    }
  ]
}
```

---

## Usuários

### 1. Registrar Novo Usuário

```bash
POST /api/registro/
Content-Type: application/json

{
  "email": "novo@example.com",
  "name": "Novo Usuário",
  "password": "senha123"
}

Response (201):
{
  "id": 5,
  "email": "novo@example.com",
  "name": "Novo Usuário"
}
```

### 2. Dados do Usuário Autenticado

```bash
GET /api/usuarios/me/
Authorization: Bearer <ACCESS_TOKEN>

Response (200):
{
  "id": 1,
  "email": "usuario@example.com",
  "name": "Usuário",
  "is_active": true,
  "is_staff": true,
  "is_superuser": true,
  "last_login": "2026-06-02T17:30:00Z",
  "groups": []
}
```

---

## Exemplos de Fluxo Completo

### Cenário: Avaliação 360° em um Time

1. **Admin cria um time e adiciona membros:**

```bash
POST /api/times/
{
  "name": "Squad Backend",
  "description": "Time responsável por APIs",
  "member_ids": [1, 2, 3, 4]
}
```

2. **Usuário 1 vê os membros do time (exceto ele mesmo):**

```bash
GET /api/times/1/team_members/
# Retorna usuários 2, 3, 4
```

3. **Usuário 1 avalia Usuário 2:**

```bash
POST /api/feedbacks/
{
  "team": 1,
  "evaluated_user": 2,
  "collaboration_rating": 5,
  "communication_rating": 4,
  "delivery_rating": 5,
  "feedback_text": "Excelente trabalho em equipe!"
}
```

4. **Usuário 2 vê seus feedbacks recebidos:**

```bash
GET /api/feedbacks/my_feedbacks/
# Vê todas as avaliações que recebeu com médias
```

5. **Admin vê todos os feedbacks do sistema:**

```bash
GET /api/feedbacks/
# Vê todos os feedbacks
```

---

## Regras de Negócio Implementadas

1. ✅ **Anonimato Total:** O sistema valida se o avaliador faz parte do time, mas **não armazena nenhuma referência** a quem realizou a avaliação.

2. ✅ **Many-to-Many:** Um usuário pode pertencer a múltiplos times.

3. ✅ **Permissões:** Apenas admins podem criar/atualizar/deletar times e gerenciar membros.

4. ✅ **Auto-avaliação:** O sistema rejeita tentativas de um usuário avaliar a si mesmo.

5. ✅ **Validação de Pertencimento:** Ambos (avaliador e avaliado) devem fazer parte do mesmo time.

6. ✅ **Notas Validadas:** As notas devem estar entre 1 e 5.

7. ✅ **Imutabilidade:** Feedbacks não podem ser atualizados ou deletados (apenas criados e lidos).

---

## Códigos de Erro

| Código | Mensagem | Causa |
|--------|----------|-------|
| 400 | Validação falhou | Dados inválidos |
| 403 | Forbidden | Sem permissão ou usuário não é membro do time |
| 404 | Not Found | Recurso não encontrado |
| 401 | Unauthorized | Token inválido ou expirado |

---

## Swagger/OpenAPI

Acesse a documentação interativa em:

- `GET /api/doc/` - Swagger UI
- `GET /api/redoc/` - ReDoc
- `GET /api/schema/` - Schema OpenAPI (JSON)
