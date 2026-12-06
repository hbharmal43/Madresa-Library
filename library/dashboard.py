"""Context for the admin index page (configured via UNFOLD["DASHBOARD_CALLBACK"])."""

from django.urls import reverse
from django.utils import timezone

from .models import Book, Loan


def dashboard_callback(request, context: dict) -> dict:
    user = request.user
    can_view_loans = user.has_perm("library.view_loan")
    can_view_books = user.has_perm("library.view_book")

    today = timezone.localdate()
    books = Book.objects.active()
    book_list = reverse("admin:library_book_changelist")

    context.update(
        {
            "title": "Dashboard",
            "today": today,
            "can_view_loans": can_view_loans,
            # Only hand out the links a user is allowed to follow.
            "checkout_url": reverse("admin:library_checkout") if user.has_perm("library.add_loan") else None,
            "checkin_url": reverse("admin:library_checkin") if user.has_perm("library.change_loan") else None,
        }
    )

    stats = []
    if can_view_books:
        stats += [
            {"title": "Books in library", "value": books.count(), "link": book_list},
            {
                "title": "Available",
                "value": books.available().count(),
                "link": f"{book_list}?status__exact=available",
            },
        ]

    if can_view_loans:
        loan_list = reverse("admin:library_loan_changelist")
        open_loans = Loan.objects.open().select_related("book", "book__shelf")
        overdue = open_loans.filter(due_date__lt=today).order_by("due_date")
        stats += [
            {"title": "Checked out", "value": open_loans.count(), "link": f"{loan_list}?state=open"},
            {
                "title": "Overdue",
                "value": overdue.count(),
                "link": f"{loan_list}?state=overdue",
                "danger": True,
            },
        ]
        context.update(
            {
                "overdue_loans": overdue[:15],
                "due_soon": open_loans.filter(due_date__gte=today).order_by("due_date")[:10],
                "recent_loans": Loan.objects.select_related("book").order_by("-checked_out_at")[:10],
            }
        )
    elif can_view_books:
        # Browse-only users get the count, linked to the book list instead of the loans.
        stats.append(
            {
                "title": "Checked out",
                "value": books.filter(status=Book.Status.CHECKED_OUT).count(),
                "link": f"{book_list}?status__exact=checked_out",
            }
        )

    context["stats"] = stats
    return context
