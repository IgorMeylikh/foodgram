from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from .models import Ingredient, Tag

User = get_user_model()

PNG_BASE64 = (
    'data:image/png;base64,'
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAgMAAABieywaAAAACVBMVEUAAAD/'
    '//9fX1/S0ecCAAAACXBIWXMAAA7EAAAOxAGVKw4bAAAACklEQVQImWNoAAAAggCB'
    'yxOyYQAAAABJRU5ErkJggg=='
)


class RecipeAPITests(APITestCase):
    def setUp(self):
        self.author = User.objects.create_user(
            email='author@example.com',
            username='author',
            password='StrongPass123!',
            first_name='Анна',
            last_name='Петрова',
        )
        self.other = User.objects.create_user(
            email='other@example.com',
            username='other',
            password='StrongPass123!',
            first_name='Иван',
            last_name='Соколов',
        )
        self.author_token = Token.objects.create(user=self.author)
        self.other_token = Token.objects.create(user=self.other)

        self.breakfast = Tag.objects.create(
            name='Завтрак',
            slug='breakfast',
        )
        self.lunch = Tag.objects.create(name='Обед', slug='lunch')

        self.potato = Ingredient.objects.create(
            name='картофель',
            measurement_unit='г',
        )
        self.sugar = Ingredient.objects.create(
            name='сахар',
            measurement_unit='г',
        )
        self.milk = Ingredient.objects.create(
            name='молоко',
            measurement_unit='мл',
        )

    def authenticate(self, token):
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {token.key}'
        )

    def create_recipe(
        self,
        name='Тестовый рецепт',
        tags=None,
        ingredients=None,
        token=None,
        auth=True,
    ):
        if auth:
            if token is None:
                token = self.author_token
            self.authenticate(token)
        else:
            self.client.credentials()
        if tags is None:
            tags = [self.breakfast.id]
        if ingredients is None:
            ingredients = [
                {'id': self.potato.id, 'amount': 300},
                {'id': self.sugar.id, 'amount': 10},
            ]
        payload = {
            'name': name,
            'text': 'Описание приготовления блюда.',
            'cooking_time': 25,
            'tags': tags,
            'ingredients': ingredients,
            'image': PNG_BASE64,
        }
        return self.client.post('/api/recipes/', payload, format='json')

    def test_create_recipe_and_validation(self):
        response = self.create_recipe()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data.keys()),
            {
                'id',
                'tags',
                'author',
                'ingredients',
                'is_favorited',
                'is_in_shopping_cart',
                'name',
                'image',
                'text',
                'cooking_time',
            },
        )
        self.assertFalse(response.data['is_favorited'])
        self.assertFalse(response.data['is_in_shopping_cart'])
        self.assertEqual(
            set(response.data['ingredients'][0].keys()),
            {'id', 'name', 'measurement_unit', 'amount'},
        )
        recipe_id = response.data['id']

        response = self.client.get(f'/api/recipes/{recipe_id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.get(
            f'/api/recipes/{recipe_id}/get-link/'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(f'/s/{recipe_id}/', response.data['short-link'])

        response = self.create_recipe(name='Без авторизации', auth=False)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.authenticate(self.author_token)
        invalid_payloads = [
            {
                'name': 'Без ингредиентов',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'image': PNG_BASE64,
            },
            {
                'name': 'Пустые ингредиенты',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'ingredients': [],
                'image': PNG_BASE64,
            },
            {
                'name': 'Повтор ингредиентов',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': PNG_BASE64,
            },
            {
                'name': 'Нулевое количество',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 0},
                ],
                'image': PNG_BASE64,
            },
            {
                'name': 'Несуществующий ингредиент',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'ingredients': [{'id': 99999, 'amount': 1}],
                'image': PNG_BASE64,
            },
            {
                'name': 'Без тегов',
                'text': 'Текст',
                'cooking_time': 10,
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': PNG_BASE64,
            },
            {
                'name': 'Пустые теги',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': PNG_BASE64,
            },
            {
                'name': 'Повтор тегов',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id, self.breakfast.id],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': PNG_BASE64,
            },
            {
                'name': 'Несуществующий тег',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [9876],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': PNG_BASE64,
            },
            {
                'name': 'Без картинки',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
            },
            {
                'name': 'Пустая картинка',
                'text': 'Текст',
                'cooking_time': 10,
                'tags': [self.breakfast.id],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': '',
            },
            {
                'name': 'Нулевое время',
                'text': 'Текст',
                'cooking_time': 0,
                'tags': [self.breakfast.id],
                'ingredients': [
                    {'id': self.potato.id, 'amount': 1},
                ],
                'image': PNG_BASE64,
            },
        ]
        for payload in invalid_payloads:
            response = self.client.post(
                '/api/recipes/',
                payload,
                format='json',
            )
            self.assertEqual(
                response.status_code,
                status.HTTP_400_BAD_REQUEST,
                payload['name'],
            )

    def test_update_delete_and_permissions(self):
        recipe_id = self.create_recipe().data['id']
        short_link = self.client.get(
            f'/api/recipes/{recipe_id}/get-link/'
        ).data['short-link']

        update_payload = {
            'name': 'Обновлённый рецепт',
            'text': 'Новое описание.',
            'cooking_time': 40,
            'tags': [self.lunch.id],
            'ingredients': [
                {'id': self.milk.id, 'amount': 200},
            ],
        }
        self.authenticate(self.author_token)
        response = self.client.patch(
            f'/api/recipes/{recipe_id}/',
            update_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Обновлённый рецепт')
        self.assertEqual(response.data['ingredients'][0]['amount'], 200)

        response = self.client.get(
            f'/api/recipes/{recipe_id}/get-link/'
        )
        self.assertEqual(response.data['short-link'], short_link)

        response = self.client.patch(
            f'/api/recipes/{recipe_id}/',
            {'name': 'Без остальных полей'},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.authenticate(self.other_token)
        response = self.client.patch(
            f'/api/recipes/{recipe_id}/',
            update_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.delete(f'/api/recipes/{recipe_id}/')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.credentials()
        response = self.client.patch(
            f'/api/recipes/{recipe_id}/',
            update_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.authenticate(self.author_token)
        response = self.client.delete(f'/api/recipes/{recipe_id}/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        response = self.client.patch(
            '/api/recipes/9876/',
            update_payload,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_filters_ordering_and_pagination(self):
        first_id = self.create_recipe(name='Первый').data['id']
        second_id = self.create_recipe(
            name='Второй',
            tags=[self.lunch.id],
        ).data['id']
        third_id = self.create_recipe(
            name='Третий',
            tags=[self.breakfast.id, self.lunch.id],
        ).data['id']

        response = self.client.get('/api/recipes/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        ids = [item['id'] for item in response.data['results']]
        self.assertEqual(ids[:3], [third_id, second_id, first_id])

        response = self.client.get('/api/recipes/?limit=2')
        self.assertEqual(len(response.data['results']), 2)
        self.assertEqual(response.data['count'], 3)

        response = self.client.get(
            '/api/recipes/?tags=breakfast&tags=lunch'
        )
        self.assertEqual(response.data['count'], 3)

        response = self.client.get(f'/api/recipes/?author={self.other.id}')
        self.assertEqual(response.data['count'], 0)

        response = self.client.get(
            f'/api/recipes/?author={self.other.id}&tags=lunch'
        )
        self.assertEqual(response.data['count'], 0)

    def test_favorites_shopping_cart_and_download(self):
        first_id = self.create_recipe(
            name='Первый рецепт',
            ingredients=[
                {'id': self.sugar.id, 'amount': 10},
                {'id': self.potato.id, 'amount': 500},
            ],
        ).data['id']
        second_id = self.create_recipe(
            name='Второй рецепт',
            ingredients=[
                {'id': self.sugar.id, 'amount': 15},
                {'id': self.milk.id, 'amount': 250},
            ],
        ).data['id']

        self.authenticate(self.author_token)
        response = self.client.post(f'/api/recipes/{first_id}/favorite/')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data.keys()),
            {'id', 'name', 'image', 'cooking_time'},
        )
        response = self.client.post(f'/api/recipes/{first_id}/favorite/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.get('/api/recipes/?is_favorited=1')
        self.assertEqual(response.data['count'], 1)
        self.assertTrue(
            response.data['results'][0]['is_favorited']
        )

        response = self.client.delete(f'/api/recipes/{first_id}/favorite/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        response = self.client.delete(f'/api/recipes/{first_id}/favorite/')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            f'/api/recipes/{first_id}/shopping_cart/'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.post(
            f'/api/recipes/{second_id}/shopping_cart/'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        response = self.client.post(
            f'/api/recipes/{first_id}/shopping_cart/'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.get('/api/recipes/?is_in_shopping_cart=1')
        self.assertEqual(response.data['count'], 2)

        response = self.client.get(
            '/api/recipes/download_shopping_cart/'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        content = response.content.decode('utf-8')
        self.assertIn('сахар (г) — 25', content)
        self.assertEqual(content.count('сахар'), 1)
        self.assertIn('картофель (г) — 500', content)
        self.assertIn('молоко (мл) — 250', content)

        response = self.client.delete(
            f'/api/recipes/{first_id}/shopping_cart/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        response = self.client.get(
            '/api/recipes/download_shopping_cart/'
        )
        content = response.content.decode('utf-8')
        self.assertIn('сахар (г) — 15', content)
        self.assertNotIn('картофель', content)

        self.client.credentials()
        response = self.client.get('/api/recipes/download_shopping_cart/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_ingredients_search_and_read_only(self):
        response = self.client.get('/api/ingredients/?name=карт')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['name'], 'картофель')

        response = self.client.post(
            '/api/ingredients/',
            {'name': 'новая', 'measurement_unit': 'г'},
            format='json',
        )
        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

        response = self.client.get('/api/tags/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data[0].keys()),
            {'id', 'name', 'slug'},
        )
        response = self.client.post(
            '/api/tags/',
            {'name': 'Новый', 'slug': 'new'},
            format='json',
        )
        self.assertEqual(
            response.status_code,
            status.HTTP_405_METHOD_NOT_ALLOWED,
        )

    def test_admin_recipe_page_shows_favorites_count(self):
        recipe_id = self.create_recipe().data['id']
        self.authenticate(self.author_token)
        self.client.post(f'/api/recipes/{recipe_id}/favorite/')
        self.authenticate(self.other_token)
        self.client.post(f'/api/recipes/{recipe_id}/favorite/')

        admin_user = User.objects.create_superuser(
            email='admin@example.com',
            username='admin',
            password='AdminStrongPass123!',
            first_name='Админ',
            last_name='Админов',
        )
        self.client.force_login(admin_user)
        response = self.client.get(
            reverse('admin:recipes_recipe_change', args=[recipe_id])
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, 'Добавлений в избранное')
        self.assertContains(response, '2')
