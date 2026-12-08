from django.urls import path

from . import views

urlpatterns = [
    path("", views.feed_view, name="feed"),
    path("my-bookmarks/", views.my_bookmarks_view, name="my_bookmarks"),
    path("bookmarks/new/", views.bookmark_create_view, name="bookmark_create"),
    path("bookmarks/<int:pk>/privacy/", views.bookmark_toggle_privacy_view, name="bookmark_toggle_privacy"),
    path("bookmarks/<int:pk>/delete/", views.bookmark_delete_view, name="bookmark_delete"),
    path("import/", views.import_bookmarks_view, name="import_bookmarks"),
    path("u/<str:username>/", views.user_profile_view, name="user_profile"),
    path("u/<str:username>/follow/", views.toggle_follow_view, name="toggle_follow"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
]
