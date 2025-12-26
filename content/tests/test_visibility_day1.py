from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from content.models import Post
from private.models import PrivateSpace, PrivateSpaceParticipant
from social.models import MasterLink

User = get_user_model()

class VisibilityDay1Tests(TestCase):
    def setUp(self):
        self.u1 = User.objects.create_user(username="u1", password="pw")
        self.u2 = User.objects.create_user(username="u2", password="pw")
        self.master = User.objects.create_user(username="master", password="pw")

        # u1 is sub of master
        MasterLink.objects.create(
            sub_user=self.u1,
            master_user=self.master,
            status=MasterLink.STATUS_APPROVED,
            master_can_view_sub_content=True,
            allow_post_immediately_capability=True,
        )

    def test_unpublished_visible_only_to_author_and_review_master(self):
        p = Post.objects.create(
            author=self.u1,
            audience=Post.AUD_PUBLIC,
            status=Post.ST_SUBMITTED,
            review_master=self.master,
            title="Pending",
            body="Body",
        )

        # u2 cannot see -> 404
        self.client.login(username="u2", password="pw")
        resp = self.client.get(reverse("feed:post_detail", args=[p.id]))
        self.assertEqual(resp.status_code, 404)

        # master can see -> 200
        self.client.logout()
        self.client.login(username="master", password="pw")
        resp = self.client.get(reverse("feed:post_detail", args=[p.id]))
        self.assertEqual(resp.status_code, 200)

        # author can see -> 200
        self.client.logout()
        self.client.login(username="u1", password="pw")
        resp = self.client.get(reverse("feed:post_detail", args=[p.id]))
        self.assertEqual(resp.status_code, 200)

    def test_private_post_no_metadata_leak_in_feed(self):
        space = PrivateSpace.objects.create(created_by=self.u1, open_to_owner=False)
        PrivateSpaceParticipant.objects.create(space=space, user=self.u1)

        private_post = Post.objects.create(
            author=self.u1,
            audience=Post.AUD_PRIVATE,
            private_space=space,
            status=Post.ST_PUBLISHED,
            title="Secret",
            body="Hidden",
        )

        # non-participant sees nothing about it
        self.client.login(username="u2", password="pw")
        resp = self.client.get(reverse("feed:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "Secret")

        # participant can see it
        self.client.logout()
        self.client.login(username="u1", password="pw")
        resp = self.client.get(reverse("feed:index"))
        self.assertContains(resp, "Secret")

    def test_public_published_visible_to_any_authed_user(self):
        Post.objects.create(
            author=self.u1,
            audience=Post.AUD_PUBLIC,
            status=Post.ST_PUBLISHED,
            title="Hello",
            body="World",
        )
        self.client.login(username="u2", password="pw")
        resp = self.client.get(reverse("feed:index"))
        self.assertContains(resp, "Hello")