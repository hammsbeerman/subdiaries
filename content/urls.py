from django.urls import path
from .views import feed_index, post_detail

app_name = "feed"

urlpatterns = [
    path("", feed_index, name="index"),
    path("posts/<int:pk>/", post_detail, name="post_detail"),
]