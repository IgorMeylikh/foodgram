from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import transaction
from PIL import Image, ImageDraw

from recipes.models import Ingredient, Recipe, RecipeIngredient, Tag
from users.models import User

ADMIN_EMAIL = 'admin@foodgram.ru'
ADMIN_PASSWORD = 'FoodgramAdmin2026!'

USERS = [
    {
        'email': ADMIN_EMAIL,
        'username': 'admin',
        'first_name': 'Администратор',
        'last_name': 'Фудграм',
        'password': ADMIN_PASSWORD,
        'is_staff': True,
        'is_superuser': True,
    },
    {
        'email': 'anna@foodgram.ru',
        'username': 'anna_chef',
        'first_name': 'Анна',
        'last_name': 'Петрова',
        'password': 'AnnaChef2026!',
        'is_staff': False,
        'is_superuser': False,
    },
    {
        'email': 'ivan@foodgram.ru',
        'username': 'ivan_cook',
        'first_name': 'Иван',
        'last_name': 'Соколов',
        'password': 'IvanCook2026!',
        'is_staff': False,
        'is_superuser': False,
    },
]

TAGS = [
    ('Завтрак', 'breakfast'),
    ('Обед', 'lunch'),
    ('Ужин', 'dinner'),
    ('Десерт', 'dessert'),
    ('Напитки', 'drinks'),
]

RECIPES = [
    {
        'author': ADMIN_EMAIL,
        'name': 'Оладьи на молоке',
        'text': (
            'Смешайте муку, сахар, соль, яйца и молоко до однородной '
            'массы. Обжарьте оладьи с двух сторон на разогретой '
            'сковороде до золотистого цвета.'
        ),
        'cooking_time': 20,
        'tags': ['breakfast', 'dessert'],
        'ingredients': [
            ('пшеничная мука', 300),
            ('сахар', 30),
            ('яйца куриные', 2),
            ('соль', 5),
            ('молоко', 200),
        ],
        'color': (245, 197, 66),
    },
    {
        'author': ADMIN_EMAIL,
        'name': 'Картофельное пюре',
        'text': (
            'Отварите картофель до готовности, слейте воду, добавьте '
            'тёплое молоко и сливочное масло. Разомните до пышной '
            'консистенции и посолите.'
        ),
        'cooking_time': 30,
        'tags': ['lunch', 'dinner'],
        'ingredients': [
            ('картофель', 1000),
            ('молоко', 200),
            ('сливочное масло', 50),
            ('соль', 5),
        ],
        'color': (233, 210, 138),
    },
    {
        'author': 'anna@foodgram.ru',
        'name': 'Борщ домашний',
        'text': (
            'Сварите бульон из говядины. Добавьте нарезанный картофель, '
            'обжаренные лук и морковь, помидоры. Варите до готовности, '
            'посолите и подавайте со сметаной.'
        ),
        'cooking_time': 90,
        'tags': ['lunch', 'dinner'],
        'ingredients': [
            ('картофель', 400),
            ('морковь', 150),
            ('лук репчатый', 100),
            ('говядина', 500),
            ('помидоры', 100),
            ('соль', 5),
            ('сметана', 100),
        ],
        'color': (178, 45, 57),
    },
    {
        'author': 'anna@foodgram.ru',
        'name': 'Творожная запеканка',
        'text': (
            'Разотрите творог с яйцами и сахаром, добавьте сметану и '
            'муку. Выложите массу в форму и запекайте в духовке при '
            '180 градусах около 35 минут.'
        ),
        'cooking_time': 45,
        'tags': ['breakfast', 'dessert'],
        'ingredients': [
            ('творог', 500),
            ('яйца куриные', 2),
            ('сахар', 80),
            ('сметана', 100),
            ('пшеничная мука', 50),
        ],
        'color': (250, 230, 190),
    },
    {
        'author': 'anna@foodgram.ru',
        'name': 'Свежий овощной салат',
        'text': (
            'Нарежьте помидоры, морковь и лук тонкими ломтиками. '
            'Посолите, заправьте подсолнечным маслом и аккуратно '
            'перемешайте.'
        ),
        'cooking_time': 15,
        'tags': ['lunch', 'dinner'],
        'ingredients': [
            ('помидоры', 300),
            ('морковь', 100),
            ('лук репчатый', 50),
            ('соль', 3),
            ('подсолнечное масло', 30),
        ],
        'color': (116, 181, 92),
    },
    {
        'author': 'ivan@foodgram.ru',
        'name': 'Куриный суп с картофелем',
        'text': (
            'Отварите курицу до готовности, добавьте картофель, '
            'морковь и лук. Варите на небольшом огне 25 минут, '
            'посолите по вкусу.'
        ),
        'cooking_time': 60,
        'tags': ['lunch', 'dinner'],
        'ingredients': [
            ('курица', 600),
            ('картофель', 400),
            ('морковь', 100),
            ('лук репчатый', 100),
            ('соль', 5),
        ],
        'color': (224, 176, 103),
    },
    {
        'author': 'ivan@foodgram.ru',
        'name': 'Рис с овощами',
        'text': (
            'Промойте рис и отварите до полуготовности. Обжарьте '
            'морковь, лук и помидоры, добавьте рис и готовьте ещё '
            '10 минут под крышкой.'
        ),
        'cooking_time': 35,
        'tags': ['lunch', 'dinner'],
        'ingredients': [
            ('рис', 200),
            ('морковь', 100),
            ('лук репчатый', 80),
            ('помидоры', 150),
            ('подсолнечное масло', 20),
        ],
        'color': (238, 190, 80),
    },
    {
        'author': 'ivan@foodgram.ru',
        'name': 'Горячий шоколад',
        'text': (
            'Доведите молоко почти до кипения, добавьте сахар и '
            'сливочное масло. Тщательно перемешайте и подавайте '
            'горячим.'
        ),
        'cooking_time': 10,
        'tags': ['drinks', 'dessert'],
        'ingredients': [
            ('молоко', 500),
            ('сахар', 40),
            ('сливочное масло', 20),
        ],
        'color': (110, 67, 48),
    },
]


def build_recipe_image(index, color):
    image = Image.new('RGB', (640, 480), color)
    draw = ImageDraw.Draw(image)
    border = (255, 255, 255)
    accent = tuple(max(0, channel - 45) for channel in color)
    draw.rectangle((20, 20, 620, 460), outline=border, width=6)
    draw.ellipse((170, 100, 470, 400), fill=border)
    draw.ellipse((205, 135, 435, 365), fill=accent)
    draw.rectangle((280, 60, 360, 110), fill=border)
    buffer = BytesIO()
    image.save(buffer, format='JPEG', quality=90)
    return ContentFile(
        buffer.getvalue(),
        name=f'seed_recipe_{index}.jpg',
    )


class Command(BaseCommand):
    help = 'Создаёт тестовых пользователей, теги и рецепты.'

    @transaction.atomic
    def handle(self, *args, **options):
        if not Ingredient.objects.exists():
            call_command('load_ingredients')

        users = {}
        for data in USERS:
            user, created = User.objects.get_or_create(
                email=data['email'],
                defaults={
                    'username': data['username'],
                    'first_name': data['first_name'],
                    'last_name': data['last_name'],
                    'is_staff': data['is_staff'],
                    'is_superuser': data['is_superuser'],
                },
            )
            if created or not user.check_password(data['password']):
                user.set_password(data['password'])
            user.username = data['username']
            user.first_name = data['first_name']
            user.last_name = data['last_name']
            user.is_staff = data['is_staff']
            user.is_superuser = data['is_superuser']
            user.is_active = True
            user.save()
            users[data['email']] = user

        tags = {}
        for name, slug in TAGS:
            tag, _ = Tag.objects.get_or_create(
                slug=slug,
                defaults={'name': name},
            )
            tags[slug] = tag

        for index, data in enumerate(RECIPES, start=1):
            if Recipe.objects.filter(name=data['name']).exists():
                continue

            recipe_tags = [tags[slug] for slug in data['tags']]
            recipe_ingredients = []
            for ingredient_name, amount in data['ingredients']:
                ingredient = Ingredient.objects.filter(
                    name=ingredient_name,
                ).first()
                if ingredient is None:
                    self.stdout.write(
                        self.style.WARNING(
                            f'Ингредиент не найден: {ingredient_name}'
                        )
                    )
                    continue
                recipe_ingredients.append((ingredient, amount))

            recipe = Recipe.objects.create(
                author=users[data['author']],
                name=data['name'],
                text=data['text'],
                cooking_time=data['cooking_time'],
                image=build_recipe_image(index, data['color']),
            )
            recipe.tags.set(recipe_tags)
            RecipeIngredient.objects.bulk_create(
                [
                    RecipeIngredient(
                        recipe=recipe,
                        ingredient=ingredient,
                        amount=amount,
                    )
                    for ingredient, amount in recipe_ingredients
                ]
            )

        self.stdout.write(
            self.style.SUCCESS('Тестовые данные готовы.')
        )
