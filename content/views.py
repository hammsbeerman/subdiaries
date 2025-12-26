from django.contrib.auth.decorators import login_required
from django.http import Http404
from django.shortcuts import get_object_or_404, render

from core.permissions import can_view_post, filter_viewable_posts
from .models import Post

@login_required
def feed_index(request):
    qs = Post.objects.select_related("author").order_by("-published_at", "-created_at")
    posts = filter_viewable_posts(request.user, qs)[:200]  # slice AFTER filtering

    if request.headers.get("HX-Request") == "true":
        return render(request, "feed/partials/post_list.html", {"posts": posts})

    return render(request, "feed/index.html", {"posts": posts})

@login_required
def post_detail(request, pk: int):
    post = get_object_or_404(Post.objects.select_related("author", "private_space"), pk=pk)
    if not can_view_post(request.user, post):
        # 404 on deny
        raise Http404()
    return render(request, "posts/post_detail.html", {"post": post})