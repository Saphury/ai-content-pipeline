from media_assets.analytics import activity
from publishing.captions import captions
from publishing.views import calendar, compose, drafts
from media_assets.export_views import prepare_export, download_export, download_collection
from media_assets.review import history, variants
from media_assets.outputs import preview as output_preview
from media_assets.generation import workspace as generation_workspace
from profiles.saved_accounts import saved_accounts
from media_assets.highlights import video as highlight_video
from media_assets.stories import stories, story_preview
from media_assets.direct import direct, cover
from media_assets.discovery import discovery
from profiles.preferences import preferences
from profiles.views import workspace, references
from django.urls import path, re_path

from accounts.views import sign_in, sign_out
from media_assets.sources import sources
from media_assets.sourcing import plan
from media_assets import views as media
from . import views

reference_path = r"^models/(?P<profile_id>[1-9][0-9]{0,17})/references/"
original_path = reference_path + r"(?P<pk>[0-9a-f]{32})/"

urlpatterns = [
    path("drafts/captions/", captions, name="captions"),
    path("drafts/captions/<int:pk>/", captions, name="edit_caption"),
    path("drafts/", drafts, name="drafts"),
    path("drafts/calendar/", calendar, name="draft_calendar"),
    path("drafts/new/<uuid:pk>/", compose, name="compose"),
    path("create/output/<uuid:pk>/", output_preview, name="output_preview"),
    path("library/", history, {"unified": True, "library": True}, name="library"),
    path("library/<slug:kind>/<int:pk>/", prepare_export, name="prepare_export"),
    path("exports/<uuid:pk>/collection/", download_collection, name="download_collection"),
    path("exports/<uuid:pk>/<int:index>/", download_export, name="download_export"),
    path("activity/", activity, name="activity"),
    path("review/", history, {"unified": True}, name="media_review"),
    path("create/variants/<int:source_id>/", variants, name="variants"),
    path("create/history/", history, name="generation_history"),
    path("create/image/", generation_workspace, name="create_image"),
    path("create/video/", generation_workspace, {"video": True}, name="create_video"),
    path("sources/stories/", stories, name="stories"),
    path("sources/stories/video/<uuid:key>/", highlight_video, name="highlight_video"),
    path("sources/stories/sample/<slug:key>/", story_preview, name="story_preview"),
    path("sources/url/", direct, name="source_url"),
    path("sources/url/cover/<uuid:key>/", cover, name="direct_cover"),
    path("sources/discovery/", discovery, name="discovery"),
    path("sources/plan/", plan, name="source_plan"),
    path("sources/sample/", media.video_sample, name="video_sample"),
    path("sources/", sources, name="sources"),
    path("sources/<uuid:pk>/preview/", media.retrieve, {"source": True}, name="source_preview"),
    path("sources/<uuid:pk>/download/", media.retrieve, {"source": True, "download": True}, name="source_download"),
    re_path(r"^models/(?P<pk>[1-9][0-9]{0,17})/settings/$", preferences, name="preferences"),
    re_path(reference_path + "$", references, name="references"),
    re_path(original_path + "preview/$", media.retrieve, name="reference_preview"),
    re_path(original_path + "download/$", media.retrieve, {"download": True}, name="reference_download"),
    re_path(r"^models/(?P<pk>[1-9][0-9]{0,17})/reference-profiles/$", saved_accounts, name="saved_accounts"),
    path("models/reference-profiles/", saved_accounts, name="reference_library"),
    path("models/", workspace, name="profiles"),
    re_path(r"^models/(?P<pk>[1-9][0-9]{0,17})/$", workspace, name="profile"),
    path("settings/", views.system_settings, name="system_settings"),
    path("sources/upload/", sources, name="source_upload"),
    path("", views.index, name="index"),
    path("login/", sign_in, name="login"),
    path("logout/", sign_out, name="logout"),
    path("check/save/", views.save_record, name="save_record"),
    path("media/upload/", media.upload, name="upload"),
    path("media/<uuid:pk>/preview/", media.retrieve, name="preview"),
    path("media/<uuid:pk>/download/", media.retrieve, {"download": True}, name="download"),
    path("health/", views.health, name="health"),
    # Public development assets are individually allowlisted.
    path("static/app.css", views.static_asset, {"path": "app.css"}, name="css"),
    path("static/app.js", views.static_asset, {"path": "app.js"}, name="js"),
]
