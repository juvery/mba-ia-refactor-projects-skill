"""Script para popular o banco com dados iniciais"""
from datetime import timedelta

from app import app, db
from database import commit, utcnow
from models.category import Category
from models.task import Task
from models.user import User


def _build_users():
    users = {
        'joao': User(name='João Silva', email='joao@email.com', role='admin'),
        'maria': User(name='Maria Santos', email='maria@email.com', role='user'),
        'pedro': User(name='Pedro Oliveira', email='pedro@email.com', role='manager'),
    }
    users['joao'].set_password('1234')
    users['maria'].set_password('abcd')
    users['pedro'].set_password('pass')
    return users


def _build_categories():
    return {
        'backend': Category(name='Backend', description='Tarefas de backend', color='#3498db'),
        'frontend': Category(name='Frontend', description='Tarefas de frontend', color='#2ecc71'),
        'devops': Category(name='DevOps', description='Tarefas de infraestrutura', color='#e74c3c'),
        'bug': Category(name='Bug', description='Correção de bugs', color='#e67e22'),
    }


def _build_tasks(users, categories):
    now = utcnow()
    tasks_data = [
        {
            'title': 'Implementar autenticação JWT',
            'description': 'Adicionar autenticação real com JWT',
            'status': 'pending',
            'priority': 1,
            'user_id': users['joao'].id,
            'category_id': categories['backend'].id,
            'due_date': now - timedelta(days=3),
        },
        {
            'title': 'Criar tela de login',
            'description': 'Tela de login responsiva',
            'status': 'in_progress',
            'priority': 2,
            'user_id': users['maria'].id,
            'category_id': categories['frontend'].id,
            'due_date': now + timedelta(days=5),
        },
        {
            'title': 'Configurar CI/CD',
            'description': 'Pipeline com GitHub Actions',
            'status': 'done',
            'priority': 2,
            'user_id': users['pedro'].id,
            'category_id': categories['devops'].id,
            'tags': 'devops,ci,github',
        },
        {
            'title': 'Corrigir bug no filtro de busca',
            'description': 'Filtro não funciona com caracteres especiais',
            'status': 'pending',
            'priority': 1,
            'user_id': users['joao'].id,
            'category_id': categories['bug'].id,
            'due_date': now - timedelta(days=1),
        },
        {
            'title': 'Adicionar paginação na API',
            'description': 'Endpoints retornam todos os registros',
            'status': 'pending',
            'priority': 3,
            'user_id': users['joao'].id,
            'category_id': categories['backend'].id,
            'due_date': now + timedelta(days=10),
        },
        {
            'title': 'Escrever testes unitários',
            'description': 'Cobertura mínima de 80%',
            'status': 'pending',
            'priority': 2,
            'user_id': users['maria'].id,
            'category_id': categories['backend'].id,
        },
        {
            'title': 'Documentar API com Swagger',
            'description': 'Gerar documentação automática',
            'status': 'cancelled',
            'priority': 4,
            'user_id': users['pedro'].id,
            'category_id': categories['backend'].id,
        },
        {
            'title': 'Refatorar models',
            'description': 'Melhorar organização dos models',
            'status': 'in_progress',
            'priority': 3,
            'user_id': users['maria'].id,
            'category_id': categories['backend'].id,
            'tags': 'refactor,tech-debt',
        },
        {
            'title': 'Configurar monitoramento',
            'description': 'Prometheus + Grafana',
            'status': 'pending',
            'priority': 4,
            'user_id': users['pedro'].id,
            'category_id': categories['devops'].id,
            'due_date': now + timedelta(days=20),
        },
        {
            'title': 'Melhorar validações de input',
            'description': 'Usar marshmallow ou pydantic',
            'status': 'pending',
            'priority': 3,
            'user_id': users['joao'].id,
            'category_id': categories['backend'].id,
            'tags': 'improvement,validation',
        },
    ]
    return [Task(**task_data) for task_data in tasks_data]


def seed_data():
    """Substitui todos os dados pelos de exemplo, em uma única transação."""
    with app.app_context():
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))

        users = _build_users()
        categories = _build_categories()
        db.session.add_all(users.values())
        db.session.add_all(categories.values())
        db.session.flush()  # gera os ids sem confirmar a transação
        db.session.add_all(_build_tasks(users, categories))
        commit()

        print("Seed concluído com sucesso!")
        print(f"  {User.count()} usuários")
        print(f"  {Category.count()} categorias")
        print(f"  {Task.count()} tasks")


if __name__ == '__main__':
    seed_data()
