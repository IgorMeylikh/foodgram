import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from recipes.models import Ingredient


class Command(BaseCommand):
    help = 'Загружает список ингредиентов из CSV-файла.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--path',
            default=None,
            help='Путь к CSV-файлу с ингредиентами.',
        )

    def handle(self, *args, **options):
        if options.get('path'):
            path = Path(options['path'])
        else:
            base_dir = Path(__file__).resolve().parents[3]
            path = base_dir / 'data' / 'ingredients.csv'
            if not path.exists():
                fallback = base_dir.parent / 'data' / 'ingredients.csv'
                if fallback.exists():
                    path = fallback

        if not path.exists():
            raise CommandError(f'Файл с ингредиентами не найден: {path}')

        ingredients = []
        with path.open(encoding='utf-8', newline='') as file:
            reader = csv.reader(file)
            for row in reader:
                if len(row) < 2:
                    continue
                name = row[0].strip()
                measurement_unit = row[1].strip()
                if not name or not measurement_unit:
                    continue
                ingredients.append(
                    Ingredient(
                        name=name,
                        measurement_unit=measurement_unit,
                    )
                )

        Ingredient.objects.bulk_create(
            ingredients,
            ignore_conflicts=True,
        )
        self.stdout.write(
            self.style.SUCCESS(
                f'Обработано ингредиентов: {len(ingredients)}'
            )
        )
