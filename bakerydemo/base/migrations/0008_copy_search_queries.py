from django.db import migrations


def copy_search_queries(apps, schema_editor):
    """검색어 기록을 wagtailsearch 에서 wagtailsearchpromotions 로 옮긴다.

    Wagtail 6.0 은 같은 일을 하던 wagtailsearchpromotions.0004_copy_queries 를 아무 일도 안 하게 바꿨다
    (Wagtail 5 를 거쳐 온 프로젝트는 이미 복사했다고 보기 때문이다). Wagtail 2.x 에서 한 번에 올리면
    wagtailsearch.0008 이 옛 테이블을 지워 검색어 기록이 사라진다. 이 마이그레이션은 run_before 로 그 삭제보다
    먼저 실행되어 같은 번호(pk)로 복사한다. 빈 DB(테스트 DB)에서는 옮길 행이 없어 아무 일도 하지 않는다.
    """
    OldQuery = apps.get_model('wagtailsearch', 'Query')
    OldDailyHits = apps.get_model('wagtailsearch', 'QueryDailyHits')
    NewQuery = apps.get_model('wagtailsearchpromotions', 'Query')
    NewDailyHits = apps.get_model('wagtailsearchpromotions', 'QueryDailyHits')

    NewQuery.objects.bulk_create(
        [NewQuery(id=q.id, query_string=q.query_string) for q in OldQuery.objects.all()],
        ignore_conflicts=True,
    )
    NewDailyHits.objects.bulk_create(
        [NewDailyHits(id=h.id, query_id=h.query_id, date=h.date, hits=h.hits) for h in OldDailyHits.objects.all()],
        ignore_conflicts=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ('base', '0007_alter_formfield_choices_and_more'),
        ('wagtailsearch', '0007_delete_editorspick'),
        ('wagtailsearchpromotions', '0003_query_querydailyhits'),
    ]

    run_before = [
        ('wagtailsearch', '0008_remove_query_and_querydailyhits_models'),
    ]

    operations = [
        migrations.RunPython(copy_search_queries, migrations.RunPython.noop),
    ]
