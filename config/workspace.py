"""Owner workspace presentation. No remote requests."""
from django.conf import settings
from django.db.models import Count, OuterRef, Q, Subquery, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from media_assets.direct_review import roots
from media_assets.models import CandidateReview, DirectReview, GenerationJob, SpendEntry
from media_assets.review import candidates
from profiles.models import Profile, ReferenceVersion


def navigation(request):
    path = request.path
    operations = not settings.PRODUCTION or settings.SOFT_LAUNCH
    sourcing = not settings.PRODUCTION or settings.APIFY_ENABLED
    source = "/sources/discovery/" if sourcing else "/sources/upload/"
    groups = [
        ("", [("/", "Dashboard", "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z")]),
        ("Workspace", [
            ("/models/", "Models", "M3 21v-2a6 6 0 0112 0v2 M13 7a4 4 0 11-8 0 4 4 0 018 0 M16 4a4 4 0 010 7 M18 14q4 1 3 7"),
            (source, "Content Sourcing", "M17 10a7 7 0 11-14 0 7 7 0 0114 0 M15 15l6 6"),
            ("/create/image/", "Create", "M10 4l2.3 6 6 2-6 2.2L10 21l-2.3-6.8L2 12l5.7-2z M19 2v5 M16.5 4.5h5"),
            ("/review/", "Media Review", "M9 3H3v6 M15 3h6v6 M3 15v6h6 M15 21h6v-6 M7 12l3 3 7-7"),
            ("/library/", "Approved Library", "M2 6h8l2 2h10l-2 12H3z M3 11h18"),
            ("/drafts/" if not settings.PRODUCTION else "/settings/#publishing", "Publishing", "M3 5h18v16H3z M7 3v4 M17 3v4 M3 10h18 M8 15l3 3 5-5")]),
        ("Management", [
            ("/create/history/", "Generation History", "M3 10a9 9 0 119 11 9 9 0 01-8-5 M3 4v6h6 M12 7v5l3 2"),
            ("/activity/", "Activity & Costs", "M4 20v-6 M10 20V9 M16 20v-8 M22 20V4 M3 10l6-6 6 4 5-6"),
            ("/settings/", "Settings", "M9 3h6l1 3 4 1 2 5-3 2v4l-5 3-2-2-3 2-5-3v-4l-2-2 2-5 4-1z M15 12a3 3 0 11-6 0 3 3 0 016 0")])]
    active = path.split('/')[1]
    if path.startswith('/create/history/'):
        active = 'history'
    if active == 'exports':
        active = 'library'
    links = []
    for label, items in groups:
        rows = []
        for url, name, icon in items:
            key = 'history' if url == '/create/history/' else url.split('/')[1]
            if not operations and key in ('history', 'create', 'review', 'library', 'activity'):
                continue
            rows.append((url, name, icon, active == key and '#' not in url))
        links.append((label, rows))
    return dict(sidebar=links, current_path=path, section=active, source_home=source)


def portraits(user):
    face = ReferenceVersion.objects.filter(profile=OuterRef("pk"), pose="face",
        original__state="ready", original__owner=user).order_by("-version")
    return Profile.objects.annotate(face_id=Subquery(face.values("original_id")[:1]))


def spending():
    today = timezone.localdate()
    return SpendEntry.objects.filter(created_at__date__gte=today.replace(day=1),
        created_at__date__lte=today).aggregate(
        month=Sum("actual", default=0),
        today=Sum("actual", filter=Q(created_at__date=today), default=0))


def overview(user):
    models = list(portraits(user).filter(active=True))
    totals = dict(pending=0, approved=0)
    for rows, reviews in [(roots(user), DirectReview.objects.filter(source=OuterRef("pk"))),
                          (candidates(user), CandidateReview.objects.filter(output=OuterRef("pk")))]:
        counts = rows.annotate(latest=Coalesce(Subquery(reviews.values("decision")[:1]), Value("pending")))
        for key, value in counts.aggregate(**{
                key: Count("pk", filter=Q(latest=key)) for key in totals}).items():
            totals[key] += value
    jobs = GenerationJob.objects.filter(dry_run=False, source__original__owner=user)
    return dict(models=models, **totals, **spending(), active_jobs=jobs.filter(finished_at=None).count(),
                recent=jobs.select_related("profile").order_by("-created_at")[:5])
