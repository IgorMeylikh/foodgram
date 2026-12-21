from django.contrib import admin
from django.db.models import Count

from .models import (
    Favorite,
    Ingredient,
    Recipe,
    RecipeIngredient,
    ShoppingCart,
    Tag,
)


class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1
    min_num = 1


@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'name',
        'author',
        'favorites_count',
        'created_at',
    )
    list_filter = ('tags', 'author')
    search_fields = (
        'name',
        'author__username',
        'author__email',
        'author__first_name',
        'author__last_name',
    )
    readonly_fields = ('favorites_count', 'created_at')
    inlines = (RecipeIngredientInline,)
    filter_horizontal = ('tags',)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            favorites_count=Count('favorite_set'),
        )

    @admin.display(
        description='Добавлений в избранное',
        ordering='favorites_count',
    )
    def favorites_count(self, obj):
        return obj.favorites_count


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'slug', 'recipe_count')
    search_fields = ('name', 'slug')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            recipes_count=Count('recipes', distinct=True),
        )

    @admin.display(description='Количество рецептов')
    def recipe_count(self, obj):
        return obj.recipes_count


@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'measurement_unit', 'recipe_count')
    search_fields = ('name',)

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            recipes_count=Count('recipes', distinct=True),
        )

    @admin.display(description='Количество рецептов')
    def recipe_count(self, obj):
        return obj.recipes_count


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'recipe', 'created_at')
    search_fields = ('user__username', 'recipe__name')


@admin.register(ShoppingCart)
class ShoppingCartAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'recipe', 'created_at')
    search_fields = ('user__username', 'recipe__name')


@admin.register(RecipeIngredient)
class RecipeIngredientAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipe', 'ingredient', 'amount')
    search_fields = ('recipe__name', 'ingredient__name')
