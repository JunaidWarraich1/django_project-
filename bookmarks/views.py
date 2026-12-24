import logging

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404, HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_http_methods, require_POST
from django.views.decorators.vary import vary_on_headers

from .forms import MAX_IMPORT_FILE_BYTES, BookmarkForm, BookmarkImportForm, RegisterForm
from .importer import MAX_IMPORT_BOOKMARKS, parse_and_import_bookmarks
from .models import Bookmark, Tag, UserProfile
from .tags import MAX_TAGS_PER_BOOKMARK

logger = logging.getLogger(__name__)


def clean_text(value):
    """Remove NUL characters: PostgreSQL refuses them and the page would crash with a 500 error."""
    return value.replace("\x00", "").strip()


def wants_partial(request):
    """True for a normal HTMX request. A history restore needs the whole page."""
    return bool(request.htmx) and not request.htmx.history_restore_request


@vary_on_headers("HX-Request")
def feed_view(request):
    tab = request.GET.get("tab", "all")
    query = clean_text(request.GET.get("q", ""))
    tag_slug = clean_text(request.GET.get("tag", ""))

    queryset = Bookmark.objects.select_related("user").prefetch_related("tags")

    if tab == "following" and request.user.is_authenticated:
        # One query: filter by the followed profiles instead of loading every user
        queryset = queryset.filter(
            user__profile__in=request.user.profile.following.all(),
            is_private=False,
        )
    else:
        tab = "all"
        queryset = queryset.filter(is_private=False)

    if tag_slug:
        queryset = queryset.filter(tags__slug=tag_slug)

    if query:
        queryset = queryset.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(tags__name__icontains=query)
            | Q(url__icontains=query)
        ).distinct()

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    popular_tags = (
        Tag.objects.filter(bookmarks__is_private=False)
        .annotate(uses=Count("bookmarks"))
        .order_by("-uses", "name")[:15]
    )

    context = {
        "page_obj": page_obj,
        "tab": tab,
        "query": query,
        "tag_slug": tag_slug,
        "popular_tags": popular_tags,
        "form": BookmarkForm() if request.user.is_authenticated else None,
        "can_add": True,  # this page has the list that a new card is added to
    }

    if wants_partial(request):
        return render(request, "bookmarks/partials/bookmark_list.html", context)

    return render(request, "bookmarks/feed.html", context)


@login_required
@vary_on_headers("HX-Request")
def my_bookmarks_view(request):
    query = clean_text(request.GET.get("q", ""))
    tag_slug = clean_text(request.GET.get("tag", ""))
    privacy = request.GET.get("privacy", "all")

    queryset = (
        Bookmark.objects.filter(user=request.user)
        .select_related("user")
        .prefetch_related("tags")
    )

    if privacy == "private":
        queryset = queryset.filter(is_private=True)
    elif privacy == "public":
        queryset = queryset.filter(is_private=False)

    if tag_slug:
        queryset = queryset.filter(tags__slug=tag_slug)

    if query:
        queryset = queryset.filter(
            Q(title__icontains=query)
            | Q(description__icontains=query)
            | Q(tags__name__icontains=query)
            | Q(url__icontains=query)
        ).distinct()

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    user_tags = Tag.objects.filter(bookmarks__user=request.user).distinct()[:20]

    context = {
        "page_obj": page_obj,
        "query": query,
        "tag_slug": tag_slug,
        "privacy": privacy,
        "user_tags": user_tags,
        "form": BookmarkForm(),
        "can_add": True,
    }

    if wants_partial(request):
        return render(request, "bookmarks/partials/bookmark_list.html", context)

    return render(request, "bookmarks/my_bookmarks.html", context)


@login_required
@require_POST
def bookmark_create_view(request):
    form = BookmarkForm(request.POST)
    if form.is_valid():
        bookmark = form.save(user=request.user)
        if request.htmx:
            return render(
                request,
                "bookmarks/partials/bookmark_card.html",
                {"bookmark": bookmark, "request": request},
            )
        messages.success(request, "Bookmark saved successfully.")
        return redirect("my_bookmarks")

    if request.htmx:
        response = render(request, "bookmarks/partials/bookmark_form.html", {"form": form}, status=400)
        response["HX-Retarget"] = "#new-bookmark-form"
        response["HX-Reswap"] = "outerHTML"
        return response
    messages.error(request, "Failed to save bookmark. Please check errors.")
    return redirect("feed")


@login_required
@require_POST
def bookmark_toggle_privacy_view(request, pk):
    bookmark = get_object_or_404(Bookmark, pk=pk, user=request.user)
    bookmark.is_private = not bookmark.is_private
    bookmark.save(update_fields=["is_private", "updated_at"])

    if request.htmx:
        return render(
            request,
            "bookmarks/partials/bookmark_card.html",
            {"bookmark": bookmark, "request": request},
        )
    return redirect("my_bookmarks")


@login_required
@require_http_methods(["DELETE", "POST"])
def bookmark_delete_view(request, pk):
    bookmark = get_object_or_404(Bookmark, pk=pk, user=request.user)
    bookmark.delete()

    if request.htmx:
        return HttpResponse("")
    messages.success(request, "Bookmark deleted.")
    return redirect("my_bookmarks")


@vary_on_headers("HX-Request")
def user_profile_view(request, username):
    if "\x00" in username:
        raise Http404
    target_user = get_object_or_404(User, username=username)
    target_profile, _ = UserProfile.objects.get_or_create(user=target_user)

    queryset = (
        Bookmark.objects.filter(user=target_user, is_private=False)
        .select_related("user")
        .prefetch_related("tags")
    )

    tag_slug = clean_text(request.GET.get("tag", ""))
    if tag_slug:
        queryset = queryset.filter(tags__slug=tag_slug)

    paginator = Paginator(queryset, 10)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    is_following = False
    if request.user.is_authenticated and request.user != target_user:
        current_profile, _ = UserProfile.objects.get_or_create(user=request.user)
        is_following = current_profile.is_following(target_profile)

    context = {
        "target_user": target_user,
        "target_profile": target_profile,
        "page_obj": page_obj,
        "is_following": is_following,
        "followers_count": target_profile.followers.count(),
        "following_count": target_profile.following.count(),
        "tag_slug": tag_slug,
    }

    if wants_partial(request):
        return render(request, "bookmarks/partials/bookmark_list.html", context)

    return render(request, "bookmarks/user_profile.html", context)


@login_required
@require_POST
def toggle_follow_view(request, username):
    if "\x00" in username:
        raise Http404
    target_user = get_object_or_404(User, username=username)
    if target_user == request.user:
        return HttpResponseForbidden("Cannot follow yourself.")

    current_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    target_profile, _ = UserProfile.objects.get_or_create(user=target_user)

    if current_profile.is_following(target_profile):
        current_profile.unfollow(target_profile)
        is_following = False
    else:
        current_profile.follow(target_profile)
        is_following = True

    context = {
        "target_user": target_user,
        "target_profile": target_profile,
        "is_following": is_following,
        "followers_count": target_profile.followers.count(),
    }

    if request.htmx:
        return render(request, "bookmarks/partials/follow_button.html", context)

    return redirect("user_profile", username=username)


@login_required
def import_bookmarks_view(request):
    if request.method == "POST":
        form = BookmarkImportForm(request.POST, request.FILES)
        if form.is_valid():
            uploaded_file = form.cleaned_data["html_file"]
            default_private = form.cleaned_data["is_private"]
            try:
                content = uploaded_file.read().decode("utf-8", errors="replace")
                result = parse_and_import_bookmarks(content, request.user, default_private)
                messages.success(
                    request,
                    f"Successfully imported {result['created']} bookmarks ({result['skipped']} skipped).",
                )
                return redirect("my_bookmarks")
            except ValueError as e:
                messages.error(request, str(e))
            except Exception:
                logger.exception("Bookmark import failed")
                messages.error(request, "Could not read that file. Please upload a valid browser bookmarks export.")
    else:
        form = BookmarkImportForm()
    context = {
        "form": form,
        "max_file_mb": MAX_IMPORT_FILE_BYTES // (1024 * 1024),
        "max_bookmarks": MAX_IMPORT_BOOKMARKS,
        "max_tags": MAX_TAGS_PER_BOOKMARK,
    }
    return render(request, "bookmarks/import.html", context)


def register_view(request):
    if request.user.is_authenticated:
        return redirect("feed")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data["password"])
            user.save()
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            messages.success(request, f"Welcome to Pinmark, @{user.username}!")
            return redirect("feed")
    else:
        form = RegisterForm()

    return render(request, "auth/register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("feed")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, @{user.username}!")
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and url_has_allowed_host_and_scheme(
                url=next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)
            return redirect("feed")
    else:
        form = AuthenticationForm()

    return render(request, "auth/login.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect("feed")
