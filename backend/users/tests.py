from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

User = get_user_model()

PNG_BASE64 = (
    'data:image/png;base64,'
    'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABAgMAAABieywaAAAACVBMVEUAAAD/'
    '//9fX1/S0ecCAAAACXBIWXMAAA7EAAAOxAGVKw4bAAAACklEQVQImWNoAAAAggCB'
    'yxOyYQAAAABJRU5ErkJggg=='
)


class UserAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='user@example.com',
            username='user_one',
            password='StrongPass123!',
            first_name='Иван',
            last_name='Иванов',
        )
        self.other = User.objects.create_user(
            email='other@example.com',
            username='user_two',
            password='StrongPass123!',
            first_name='Пётр',
            last_name='Петров',
        )
        self.token = Token.objects.create(user=self.user)
        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.token.key}'
        )

    def test_registration_login_and_logout(self):
        data = {
            'email': 'new@example.com',
            'username': 'new_user',
            'first_name': 'Анна',
            'last_name': 'Смирнова',
            'password': 'NewStrongPass123!',
        }
        response = self.client.post('/api/users/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data.keys()),
            {'id', 'username', 'first_name', 'last_name', 'email'},
        )

        duplicate_email = {
            **data,
            'username': 'another_user',
        }
        response = self.client.post(
            '/api/users/',
            duplicate_email,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        invalid_username = {
            **data,
            'email': 'other_new@example.com',
            'username': 'bad$username',
        }
        response = self.client.post(
            '/api/users/',
            invalid_username,
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            '/api/auth/token/login/',
            {
                'email': 'new@example.com',
                'password': 'NewStrongPass123!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        auth_token = response.data['auth_token']
        self.assertTrue(auth_token)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {auth_token}'
        )
        response = self.client.post('/api/auth/token/logout/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_me_profile_and_password_change(self):
        self.client.credentials()
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.token.key}'
        )
        response = self.client.get('/api/users/me/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            set(response.data.keys()),
            {
                'id',
                'username',
                'first_name',
                'last_name',
                'email',
                'is_subscribed',
                'avatar',
            },
        )
        self.assertFalse(response.data['is_subscribed'])
        self.assertIsNone(response.data['avatar'])

        response = self.client.post(
            '/api/users/set_password/',
            {
                'current_password': 'WrongPassword123!',
                'new_password': 'AnotherPass456!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            '/api/users/set_password/',
            {
                'current_password': 'StrongPass123!',
                'new_password': 'AnotherPass456!',
            },
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('AnotherPass456!'))

    def test_avatar_set_and_delete(self):
        response = self.client.put(
            '/api/users/me/avatar/',
            {'avatar': PNG_BASE64},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(set(response.data.keys()), {'avatar'})
        self.assertIsInstance(response.data['avatar'], str)

        response = self.client.get('/api/users/me/')
        self.assertIsInstance(response.data['avatar'], str)

        response = self.client.put(
            '/api/users/me/avatar/',
            {},
            format='json',
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.delete('/api/users/me/avatar/')
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        response = self.client.get('/api/users/me/')
        self.assertIsNone(response.data['avatar'])

        self.client.credentials()
        response = self.client.delete('/api/users/me/avatar/')
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_users_list_pagination_and_profile(self):
        self.client.credentials()
        response = self.client.get('/api/users/?limit=1')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertIn('count', response.data)
        self.assertIn('next', response.data)
        self.assertEqual(
            set(response.data['results'][0].keys()),
            {
                'id',
                'username',
                'first_name',
                'last_name',
                'email',
                'is_subscribed',
                'avatar',
            },
        )

        response = self.client.get(f'/api/users/{self.user.id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data['is_subscribed'])

        response = self.client.get('/api/users/9876/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_subscriptions(self):
        self.client.credentials()
        response = self.client.post(
            f'/api/users/{self.other.id}/subscribe/'
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        self.client.credentials(
            HTTP_AUTHORIZATION=f'Token {self.token.key}'
        )
        response = self.client.post(
            f'/api/users/{self.user.id}/subscribe/'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            f'/api/users/{self.other.id}/subscribe/?recipes_limit=1'
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['is_subscribed'])
        self.assertIn('recipes', response.data)
        self.assertIn('recipes_count', response.data)

        response = self.client.post(
            f'/api/users/{self.other.id}/subscribe/'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.get('/api/users/subscriptions/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        self.assertEqual(
            response.data['results'][0]['id'],
            self.other.id,
        )

        response = self.client.get(
            '/api/users/subscriptions/?limit=1&recipes_limit=1'
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)

        response = self.client.post('/api/users/9876/subscribe/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        response = self.client.delete(
            f'/api/users/{self.other.id}/subscribe/'
        )
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)

        response = self.client.delete(
            f'/api/users/{self.other.id}/subscribe/'
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_admin_pages_available(self):
        admin_user = User.objects.create_superuser(
            email='admin@example.com',
            username='admin_user',
            password='AdminStrongPass123!',
            first_name='Админ',
            last_name='Админов',
        )
        client = Client()
        client.force_login(admin_user)
        urls = [
            reverse('admin:index'),
            reverse('admin:users_user_changelist'),
            reverse('admin:recipes_recipe_changelist'),
            reverse('admin:recipes_ingredient_changelist'),
            reverse('admin:recipes_tag_changelist'),
        ]
        for url in urls:
            response = client.get(url)
            self.assertEqual(response.status_code, status.HTTP_200_OK)
