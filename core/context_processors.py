from tenancy.models import Membership

def active_org_context(request):
    if not request.user.is_authenticated:
        return {"active_org": None, "membership": None}

    # Day 1 minimal: pick first membership as active org (session selection comes Day 2)
    membership = (
        Membership.objects.filter(user=request.user)
        .select_related("org")
        .order_by("org_id")
        .first()
    )
    return {"active_org": membership.org if membership else None, "membership": membership}