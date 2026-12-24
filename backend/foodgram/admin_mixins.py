from django.contrib import admin
from django.db.models import Count


class RecipeCountAdminMixin:
    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            recipes_count=Count('recipes', distinct=True),
        )

    @admin.display(description='Количество рецептов')
    def recipe_count(self, obj):
        return obj.recipes_count
