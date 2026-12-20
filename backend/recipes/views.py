from django.db.models import Sum
from django.http import HttpResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .models import (
    Favorite,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingCart,
    Tag,
)
from .permissions import IsAuthorOrReadOnly
from .serializers import (
    IngredientSerializer,
    RecipeCreateSerializer,
    RecipeMinifiedSerializer,
    RecipeReadSerializer,
    RecipeUpdateSerializer,
    TagSerializer,
)


def is_filter_enabled(value):
    return (value or '').lower() in ('1', 'true')


class TagViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Tag.objects.all().order_by('id')
    serializer_class = TagSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class IngredientViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Ingredient.objects.all().order_by('name', 'id')
    serializer_class = IngredientSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        queryset = Ingredient.objects.all().order_by('name', 'id')
        name = self.request.query_params.get('name')
        if name:
            queryset = queryset.filter(name__istartswith=name)
        return queryset


class RecipeViewSet(
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Recipe.objects.all()
    serializer_class = RecipeReadSerializer
    lookup_value_regex = r'\d+'

    def get_queryset(self):
        queryset = (
            Recipe.objects
            .select_related('author')
            .prefetch_related(
                'tags',
                'recipe_ingredients__ingredient',
            )
            .order_by('-created_at', '-id')
        )

        if self.action != 'list':
            return queryset

        params = self.request.query_params

        author = params.get('author')
        if author is not None:
            try:
                queryset = queryset.filter(author_id=int(author))
            except (TypeError, ValueError):
                return queryset.none()

        tags = params.getlist('tags')
        if tags:
            slugs = []
            for raw_tag in tags:
                slugs.extend(
                    slug.strip()
                    for slug in raw_tag.split(',')
                    if slug.strip()
                )
            if slugs:
                queryset = queryset.filter(
                    tags__slug__in=slugs,
                ).distinct()

        user = self.request.user

        if is_filter_enabled(params.get('is_favorited')):
            if user.is_authenticated:
                queryset = queryset.filter(
                    favorites__user=user,
                ).distinct()
            else:
                queryset = queryset.none()

        if is_filter_enabled(params.get('is_in_shopping_cart')):
            if user.is_authenticated:
                queryset = queryset.filter(
                    shopping_cart__user=user,
                ).distinct()
            else:
                queryset = queryset.none()

        return queryset

    def get_permissions(self):
        if self.action in ('list', 'retrieve', 'get_link'):
            return [AllowAny()]
        if self.action in ('update', 'partial_update', 'destroy'):
            return [IsAuthenticated(), IsAuthorOrReadOnly()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        serializer = RecipeCreateSerializer(
            data=request.data,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        recipe = serializer.save()
        response_serializer = RecipeReadSerializer(
            recipe,
            context=self.get_serializer_context(),
        )
        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )

    def update(self, request, *args, **kwargs):
        return self._update_recipe(request, partial=False)

    def partial_update(self, request, *args, **kwargs):
        return self._update_recipe(request, partial=True)

    def _update_recipe(self, request, partial):
        instance = self.get_object()
        serializer = RecipeUpdateSerializer(
            instance,
            data=request.data,
            context=self.get_serializer_context(),
        )
        serializer.is_valid(raise_exception=True)
        recipe = serializer.save()
        response_serializer = RecipeReadSerializer(
            recipe,
            context=self.get_serializer_context(),
        )
        return Response(response_serializer.data)

    @action(detail=True, methods=['get'], url_path='get-link')
    def get_link(self, request, pk=None):
        recipe = self.get_object()
        short_link = request.build_absolute_uri(f'/s/{recipe.id}/')
        return Response({'short-link': short_link})

    def _get_minified_recipe_response(self, recipe, status_code):
        serializer = RecipeMinifiedSerializer(
            recipe,
            context=self.get_serializer_context(),
        )
        return Response(serializer.data, status=status_code)

    @action(detail=True, methods=['post', 'delete'], url_path='favorite')
    def favorite(self, request, pk=None):
        recipe = self.get_object()

        if request.method == 'POST':
            _, created = Favorite.objects.get_or_create(
                user=request.user,
                recipe=recipe,
            )
            if not created:
                return Response(
                    {'errors': 'Рецепт уже добавлен в избранное.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return self._get_minified_recipe_response(
                recipe,
                status.HTTP_201_CREATED,
            )

        deleted, _ = Favorite.objects.filter(
            user=request.user,
            recipe=recipe,
        ).delete()
        if not deleted:
            return Response(
                {'errors': 'Рецепта нет в избранном.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post', 'delete'], url_path='shopping_cart')
    def shopping_cart(self, request, pk=None):
        recipe = self.get_object()

        if request.method == 'POST':
            _, created = ShoppingCart.objects.get_or_create(
                user=request.user,
                recipe=recipe,
            )
            if not created:
                return Response(
                    {'errors': 'Рецепт уже добавлен в список покупок.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return self._get_minified_recipe_response(
                recipe,
                status.HTTP_201_CREATED,
            )

        deleted, _ = ShoppingCart.objects.filter(
            user=request.user,
            recipe=recipe,
        ).delete()
        if not deleted:
            return Response(
                {'errors': 'Рецепта нет в списке покупок.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(
        detail=False,
        methods=['get'],
        url_path='download_shopping_cart',
    )
    def download_shopping_cart(self, request):
        rows = (
            RecipeIngredient.objects
            .filter(recipe__shopping_cart__user=request.user)
            .values(
                'ingredient__name',
                'ingredient__measurement_unit',
            )
            .annotate(total=Sum('amount'))
            .order_by('ingredient__name')
        )
        lines = [
            '{name} ({unit}) — {total}'.format(
                name=row['ingredient__name'],
                unit=row['ingredient__measurement_unit'],
                total=row['total'],
            )
            for row in rows
        ]
        content = '\n'.join(lines)
        if lines:
            content += '\n'
        response = HttpResponse(
            content,
            content_type='text/plain; charset=utf-8',
        )
        response['Content-Disposition'] = (
            'attachment; filename="shopping-list.txt"'
        )
        return response
