from __future__ import annotations

from django.contrib.auth import get_user_model
from django.db.models import Q, QuerySet

from content.models import Post
from moderation.models import GlobalModeratorAccessGrant, Report
from private.models import PrivateSpace, PrivateSpaceParticipant
from social.models import Friendship, MasterLink
from tenancy.models import Membership, TenantGroupMembership

User = get_user_model()

def require_auth(user) -> bool:
    return bool(user and user.is_authenticated)

def is_friend(a: User, b: User) -> bool:
    if a.pk == b.pk:
        return True
    # Friendship is stored as user_a/user_b; ensure both directions checked.
    return Friendship.objects.filter(
        Q(user_a=a, user_b=b) | Q(user_a=b, user_b=a)
    ).exists()

def get_active_master(sub: User) -> User | None:
    ml = MasterLink.objects.filter(sub_user=sub, status=MasterLink.STATUS_APPROVED).select_related("master_user").first()
    return ml.master_user if ml else None

def can_master_view_sub_content(master: User, sub: User) -> bool:
    return MasterLink.objects.filter(
        sub_user=sub,
        master_user=master,
        status=MasterLink.STATUS_APPROVED,
        master_can_view_sub_content=True,
    ).exists()

def can_sub_use_post_immediately(sub: User) -> bool:
    return MasterLink.objects.filter(
        sub_user=sub,
        status=MasterLink.STATUS_APPROVED,
        allow_post_immediately_capability=True,
    ).exists()

def is_org_member(user: User, org_id: int) -> bool:
    return Membership.objects.filter(user=user, org_id=org_id).exists()

def org_is_owner(user: User, org_id: int) -> bool:
    return Membership.objects.filter(user=user, org_id=org_id, role=Membership.ROLE_OWNER).exists()

def can_view_tenant_post(user: User, post: Post) -> bool:
    if post.audience != Post.AUD_TENANT or not post.org_id:
        return False
    if not is_org_member(user, post.org_id):
        return False
    # If no group targeting, any member can view
    if not post.tenant_groups.exists():
        return True
    return TenantGroupMembership.objects.filter(user=user, group__in=post.tenant_groups.all()).exists() or org_is_owner(user, post.org_id)

def is_private_participant(user: User, space_id: int) -> bool:
    return PrivateSpaceParticipant.objects.filter(space_id=space_id, user=user).exists()

def can_owner_view_private_space(user: User, space: PrivateSpace) -> bool:
    if not space.org_id or not space.open_to_owner:
        return False
    return org_is_owner(user, space.org_id)

def is_blocked_on_post(user: User, post: Post) -> bool:
    return post.blocks.filter(blocked_user=user).exists()

def _global_mod_has_grant(user: User, post: Post) -> bool:
    # Day 1 minimal: only allow grants to posts (expand later)
    if not require_auth(user):
        return False
    # A grant exists if there is a report referencing the post and a grant for this user.
    return GlobalModeratorAccessGrant.objects.filter(
        granted_to_user=user,
        report__post=post,
    ).exists()

def can_view_unpublished_post(user: User, post: Post) -> bool:
    if user.pk == post.author_id:
        return True
    if post.review_master_id and user.pk == post.review_master_id:
        return True
    # global mod only via grant
    return _global_mod_has_grant(user, post)

def can_view_post(user: User, post: Post) -> bool:
    if not require_auth(user):
        return False

    if user.pk == post.author_id:
        return True

    # hard deny: blocks override (we are NOT using participant blocks, but master/general blocks still apply)
    if is_blocked_on_post(user, post):
        return False

    # unpublished visibility
    if post.status != Post.ST_PUBLISHED:
        return can_view_unpublished_post(user, post)

    # published: audience rules
    if post.audience == Post.AUD_PUBLIC:
        return True

    if post.audience == Post.AUD_FRIENDS:
        if is_friend(user, post.author):
            return True
        # master overlay for Friends
        if can_master_view_sub_content(user, post.author):
            return True
        return False

    if post.audience == Post.AUD_TENANT:
        return can_view_tenant_post(user, post)

    if post.audience == Post.AUD_PRIVATE:
        # must have private_space per model clean()
        space = post.private_space
        if is_private_participant(user, space.id):
            return True
        if can_owner_view_private_space(user, space):
            return True
        return _global_mod_has_grant(user, post)

    return False

def filter_viewable_posts(user: User, qs: QuerySet[Post]) -> QuerySet[Post]:
    """
    Day 1 safe filter:
    - public published posts are always included
    - other posts are filtered in python-level check by id list to avoid leaks
      (optimize later with Q objects).
    """
    if not require_auth(user):
        return qs.none()


    # We need additional candidates that could be viewable:
    candidate_qs = qs.select_related("author", "private_space").prefetch_related("tenant_groups", "blocks")

    viewable_ids = []
    for p in candidate_qs:
        if can_view_post(user, p):
            viewable_ids.append(p.id)

    return qs.filter(id__in=viewable_ids).order_by("-published_at", "-created_at")