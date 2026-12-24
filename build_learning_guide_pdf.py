import os
import sys
from guide_snippets import SNIPPETS
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
    KeepTogether,
    HRFlowable,
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#64748b"))

        if self._pageNumber > 1:
            self.drawString(54, 750, "Pinmark — Architecture & Engineering Masterclass")
            self.drawRightString(558, 750, "Muhammad Junaid Warraich")
            self.setStrokeColor(colors.HexColor("#e2e8f0"))
            self.setLineWidth(0.6)
            self.line(54, 742, 558, 742)

        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 36, page_str)
        self.drawString(54, 36, "Hypermedia-Driven Architecture with Django 5 & HTMX")
        self.setStrokeColor(colors.HexColor("#e2e8f0"))
        self.setLineWidth(0.6)
        self.line(54, 46, 558, 46)

        self.restoreState()


def create_pdf(filename):
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54,
    )

    styles = getSampleStyleSheet()

    c_primary = colors.HexColor("#0f172a")
    c_secondary = colors.HexColor("#1e293b")
    c_accent = colors.HexColor("#b45309")
    c_brand = colors.HexColor("#d97706")
    c_text = colors.HexColor("#1e293b")
    c_muted = colors.HexColor("#64748b")
    c_bg_code = colors.HexColor("#f8fafc")
    c_border = colors.HexColor("#e2e8f0")
    c_callout_bg = colors.HexColor("#fffbeb")
    c_callout_border = colors.HexColor("#f59e0b")

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=28,
        textColor=c_primary,
        spaceAfter=6,
    )

    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=12,
        leading=16,
        textColor=c_accent,
        spaceAfter=14,
    )

    meta_style = ParagraphStyle(
        "DocMeta",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=c_muted,
        spaceAfter=20,
    )

    h1_style = ParagraphStyle(
        "SectionH1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=15,
        leading=19,
        textColor=c_primary,
        spaceBefore=14,
        spaceAfter=8,
        keepWithNext=True,
    )

    h2_style = ParagraphStyle(
        "SectionH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=c_secondary,
        spaceBefore=10,
        spaceAfter=4,
        keepWithNext=True,
    )

    body_style = ParagraphStyle(
        "DocBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=c_text,
        alignment=TA_LEFT,
        spaceAfter=7,
    )

    bullet_style = ParagraphStyle(
        "DocBullet",
        parent=body_style,
        leftIndent=14,
        bulletIndent=4,
        spaceAfter=4,
    )

    code_style = ParagraphStyle(
        "CodeText",
        fontName="Courier",
        fontSize=8,
        leading=10.5,
        textColor=colors.HexColor("#0f172a"),
    )

    callout_style = ParagraphStyle(
        "CalloutText",
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#78350f"),
    )

    table_header_style = ParagraphStyle(
        "TableHeader",
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=colors.white,
    )

    table_cell_style = ParagraphStyle(
        "TableCell",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=c_text,
    )

    table_cell_bold = ParagraphStyle(
        "TableCellBold",
        fontName="Helvetica-Bold",
        fontSize=8,
        leading=11,
        textColor=c_primary,
    )

    def code_box(code_text):
        # Courier has no emoji, so characters outside cp1252 are left out of the PDF.
        text = code_text.encode("cp1252", "ignore").decode("cp1252")
        rows = [[Preformatted(line or " ", code_style, maxLineLength=100, newLineChars="")] for line in text.split("\n")]
        t = Table(rows, colWidths=[504])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), c_bg_code),
                    ("BOX", (0, 0), (-1, -1), 0.75, c_border),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        return t

    def callout_box(text, prefix="KEY TAKEAWAY: "):
        content = f"<b>{prefix}</b>{text}"
        p = Paragraph(content, callout_style)
        t = Table([[p]], colWidths=[504])
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), c_callout_bg),
                    ("BOX", (0, 0), (-1, -1), 1, c_callout_border),
                    ("LINEBEFORE", (0, 0), (0, -1), 3, c_brand),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ]
            )
        )
        return t

    story = []

    story.append(Paragraph("Pinmark Architecture & Engineering Guide", title_style))
    story.append(
        Paragraph(
            "Complete Mastery Handbook: Hypermedia, Django Q Lookups, Social Graphs, DOM Scraping & Pagination",
            subtitle_style,
        )
    )

    meta_text = (
        "<b>Author:</b> Muhammad Junaid Warraich &nbsp;|&nbsp; "
        "<b>Project:</b> Social Bookmarking Site (Pinboard-like) &nbsp;|&nbsp; "
        "<b>Stack:</b> Django 5.2, HTMX 1.9, BeautifulSoup4, Tailwind CSS"
    )
    story.append(Paragraph(meta_text, meta_style))
    story.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=0, spaceAfter=14))

    story.append(Paragraph("1. Executive Summary & Architectural Paradigm", h1_style))
    story.append(
        Paragraph(
            "Pinmark is a high-efficiency social bookmarking platform modeled after Pinboard. "
            "Unlike typical modern web applications that duplicate business logic across heavy JavaScript client runtimes "
            "(React, Angular, Vue) communicating via JSON REST endpoints, Pinmark implements the <b>Hypermedia-Driven Architecture (HDA)</b>. "
            "In this model, the server remains the single source of truth for both business rules and HTML rendering, while the browser "
            "uses declarative HTMX attributes to swap focused HTML fragments directly into the DOM.",
            body_style,
        )
    )

    story.append(
        callout_box(
            'Server-rendered HTML fragments mean no separate JSON API and no client-side state store: the server stays the single source of truth.',
            "ARCHITECTURAL PHILOSOPHY: ",
        )
    )
    story.append(Spacer(1, 10))

    story.append(Paragraph("Comparative Architectural Analysis", h2_style))
    arch_data = [
        [
            Paragraph("Metric", table_header_style),
            Paragraph("Traditional Multi-Page App", table_header_style),
            Paragraph("Single Page App (React/Vue)", table_header_style),
            Paragraph("Hypermedia App (Pinmark / HTMX)", table_header_style),
        ],
        [
            Paragraph("State Location", table_cell_bold),
            Paragraph("Server only", table_cell_style),
            Paragraph("Duplicated (Client + Server)", table_cell_style),
            Paragraph("Server only (Single Source of Truth)", table_cell_style),
        ],
        [
            Paragraph("Payload Transferred", table_cell_bold),
            Paragraph("Full HTML document (heavy)", table_cell_style),
            Paragraph("Raw JSON data", table_cell_style),
            Paragraph("Focused HTML fragments (lightweight)", table_cell_style),
        ],
        [
            Paragraph("Client JS Footprint", table_cell_bold),
            Paragraph("Zero / Minimal", table_cell_style),
            Paragraph('Larger JS bundles', table_cell_style),
            Paragraph('Small (HTMX plus a short inline script)', table_cell_style),
        ],
        [
            Paragraph("User Experience", table_cell_bold),
            Paragraph("Screen flickers on full reloads", table_cell_style),
            Paragraph('Smooth, needs client state handling', table_cell_style),
            Paragraph('In-place swaps without full reloads', table_cell_style),
        ],
    ]
    t_arch = Table(arch_data, colWidths=[100, 134, 135, 135])
    t_arch.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), c_primary),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t_arch)
    story.append(Spacer(1, 14))

    story.append(Paragraph("2. Core Learning Concept #1: HTMX Partial Updates", h1_style))
    story.append(
        Paragraph(
            "HTMX extends native HTML by allowing any element (not just &lt;form&gt; and &lt;a&gt;) to make HTTP requests, "
            "and allowing responses to target any DOM element (not just the entire window).",
            body_style,
        )
    )

    story.append(Paragraph("A. Key HTMX Attributes Explained", h2_style))
    htmx_attr_data = [
        [
            Paragraph("Attribute", table_header_style),
            Paragraph("Purpose & Mechanics", table_header_style),
            Paragraph("Usage in Pinmark", table_header_style),
        ],
        [
            Paragraph("hx-get / hx-post", table_cell_bold),
            Paragraph("Issues an asynchronous AJAX request to the specified endpoint.", table_cell_style),
            Paragraph('hx-get for live search and pagination (tabs are normal links).', table_cell_style),
        ],
        [
            Paragraph("hx-target", table_cell_bold),
            Paragraph("CSS selector specifying where the returned HTML should be injected.", table_cell_style),
            Paragraph("hx-target=\"#bookmark-list\" to refresh only the cards grid.", table_cell_style),
        ],
        [
            Paragraph("hx-swap", table_cell_bold),
            Paragraph("Controls the DOM insertion strategy: innerHTML, outerHTML, afterbegin, delete.", table_cell_style),
            Paragraph('outerHTML on both the privacy toggle and delete.', table_cell_style),
        ],
        [
            Paragraph("hx-trigger", table_cell_bold),
            Paragraph("Specifies the triggering event and modifiers like debounce delay.", table_cell_style),
            Paragraph("keyup changed delay:300ms, search on the search input.", table_cell_style),
        ],
        [
            Paragraph("hx-include", table_cell_bold),
            Paragraph("Pulls values from other elements into the GET/POST payload.", table_cell_style),
            Paragraph("Includes current tab and active tag filter during live search.", table_cell_style),
        ],
    ]
    t_htmx = Table(htmx_attr_data, colWidths=[100, 204, 200])
    t_htmx.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), c_secondary),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t_htmx)
    story.append(Spacer(1, 10))

    story.append(Paragraph("B. The Dual-Response Server Pattern (request.htmx)", h2_style))
    story.append(
        Paragraph(
            'The list views (feed, my bookmarks, user profile) call <code>wants_partial()</code>. A normal HTMX request gets only <code>bookmark_list.html</code>. A direct visit, or a browser history restore, gets the full page. The <code>Vary: HX-Request</code> header stops caches from mixing the two:',
            body_style,
        )
    )

    story.append(code_box(SNIPPETS["wants_partial"]()))
    story.append(Spacer(1, 8))

    story.append(Paragraph("C. Real Code Deep-Dive: Debounced Live Search", h2_style))
    story.append(code_box(SNIPPETS["search"]()))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "<b>Why debouncing matters:</b> Without <code>delay:300ms</code>, typing a 10-character query sends 10 separate SQL requests. "
            "Debouncing ensures the network request fires only after the user stops typing for 300 milliseconds.",
            body_style,
        )
    )
    story.append(Spacer(1, 10))

    story.append(Paragraph("D. Atomic In-Place Card Actions", h2_style))
    story.append(
        Paragraph(
            "When the user clicks the <b>Public/Private</b> button or <b>Delete</b> button on a bookmark card:",
            body_style,
        )
    )
    story.append(code_box(SNIPPETS["toggle"]()))
    story.append(Spacer(1, 6))
    story.append(code_box(SNIPPETS["delete"]()))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            'Each button targets its own card (<code>#bookmark-ID</code>). Privacy returns the new card. Delete returns an empty response, and <code>outerHTML</code> replaces the card with nothing. Both views only find bookmarks owned by the signed-in user.',
            body_style,
        )
    )

    story.append(PageBreak())

    story.append(Paragraph("3. Core Learning Concept #2: Django Q Objects & Search", h1_style))
    story.append(
        Paragraph(
            "Standard Django QuerySet filtering with keyword arguments uses logical <b>AND</b> exclusively: "
            "<code>Bookmark.objects.filter(title__icontains=q, description__icontains=q)</code> will only match records where "
            "both fields contain the query simultaneously. Real-world full-text search requires logical <b>OR</b>.",
            body_style,
        )
    )

    story.append(Paragraph("A. Python Q Object Syntax & Operators", h2_style))
    story.append(
        Paragraph(
            "A <code>Q</code> object encapsulates a SQL WHERE condition. They can be combined using bitwise operators:",
            body_style,
        )
    )
    story.append(Paragraph("&bull; <b>| (OR):</b> <code>Q(title__icontains=q) | Q(description__icontains=q)</code>", bullet_style))
    story.append(Paragraph("&bull; <b>& (AND):</b> <code>Q(is_private=False) & Q(tags__name='python')</code>", bullet_style))
    story.append(Paragraph("&bull; <b>~ (NOT):</b> <code>~Q(user=request.user)</code> (negation)", bullet_style))
    story.append(Spacer(1, 6))

    story.append(Paragraph('B. The Real Feed View in Pinmark', h2_style))
    story.append(code_box(SNIPPETS["feed_view"]()))
    story.append(Spacer(1, 6))

    story.append(Paragraph('C. Under the Hood: Generated SQL (simplified, SQLite, public feed)', h2_style))
    code_sql = """SELECT DISTINCT "bookmarks_bookmark"."id", "bookmarks_bookmark"."title", ...
FROM "bookmarks_bookmark"
LEFT OUTER JOIN "bookmarks_bookmark_tags" 
    ON ("bookmarks_bookmark"."id" = "bookmarks_bookmark_tags"."bookmark_id")
LEFT OUTER JOIN "bookmarks_tag" 
    ON ("bookmarks_bookmark_tags"."tag_id" = "bookmarks_tag"."id")
WHERE NOT "bookmarks_bookmark"."is_private" AND (
    "bookmarks_bookmark"."title" LIKE '%python%' ESCAPE '\\'
    OR "bookmarks_bookmark"."description" LIKE '%python%' ESCAPE '\\'
    OR "bookmarks_bookmark"."url" LIKE '%python%' ESCAPE '\\'
    OR "bookmarks_tag"."name" LIKE '%python%' ESCAPE '\\'
);"""
    story.append(code_box(code_sql))
    story.append(Spacer(1, 6))

    story.append(
        callout_box(
            "Because tags is a ManyToManyField, joining bookmarks_tag generates multiple SQL rows for bookmarks with multiple tags. "
            "Without .distinct(), a bookmark having 3 tags matching 'python' would appear 3 separate times in search results. "
            ".distinct() ensures SQL deduplication.",
            "CRITICAL DATABASE INVARIANT: ",
        )
    )
    story.append(Spacer(1, 14))

    story.append(Paragraph("4. Core Learning Concept #3: Custom Template Filters", h1_style))
    story.append(
        Paragraph(
            "Django deliberately restricts arbitrary Python code execution inside template interpolation tags <code>{{ ... }}</code>. "
            "To transform data presentationally, developers create <b>Custom Template Filters</b> inside a <code>templatetags/</code> package.",
            body_style,
        )
    )

    story.append(Paragraph("A. The 'domain' Filter: URL Parsing", h2_style))
    story.append(
        Paragraph(
            "Raw URLs like <code>https://www.github.com/torvalds/linux?tab=readme</code> are cluttered. "
            "The <code>domain</code> filter extracts the clean hostname (<code>github.com</code>):",
            body_style,
        )
    )
    story.append(code_box(SNIPPETS["domain"]()))
    story.append(Spacer(1, 8))

    story.append(Paragraph("B. The 'highlight' Filter: Escape First, Then Mark", h2_style))
    story.append(
        Paragraph(
            "To highlight search keywords inside titles and descriptions, we compile a case-insensitive regular expression "
            "and wrap occurrences with an HTML <code>&lt;mark&gt;</code> badge:",
            body_style,
        )
    )
    story.append(code_box(SNIPPETS["highlight"]()))
    story.append(Spacer(1, 6))

    story.append(
        callout_box(
            'Django escapes template output to prevent Cross-Site Scripting (XSS). Titles and descriptions come from users, so the filter escapes every piece of their text itself, and only the fixed &lt;mark&gt; tag is left as HTML. Calling mark_safe() on unescaped user text would be a stored XSS hole, because mark_safe() cleans nothing.',
            "SECURITY & RENDERING INVARIANT: ",
        )
    )

    story.append(PageBreak())

    story.append(Paragraph("5. Core Learning Concept #4: Asymmetrical Social Graph (ManyToManyField)", h1_style))
    story.append(
        Paragraph(
            "In relational modeling, social connections fall into two distinct architectures:",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "1. <b>Symmetrical (Bidirectional):</b> Facebook friends. If Alice is friends with Bob, Bob is automatically friends with Alice.<br/>"
            "2. <b>Asymmetrical (Unidirectional):</b> Twitter, GitHub, Pinboard. If Alice follows Bob, Bob does <i>not</i> automatically follow Alice.",
            body_style,
        )
    )

    story.append(Paragraph("A. Model Implementation in bookmarks/models.py", h2_style))
    story.append(code_box(SNIPPETS["profile"]()))
    story.append(Spacer(1, 8))

    story.append(Paragraph("B. Database Schema Architecture Under the Hood", h2_style))
    story.append(
        Paragraph(
            "Django generates an intermediary table named <code>bookmarks_userprofile_following</code> with two foreign keys:",
            body_style,
        )
    )
    story.append(Paragraph("&bull; <code>from_userprofile_id</code>: The profile who initiated the follow.", bullet_style))
    story.append(Paragraph("&bull; <code>to_userprofile_id</code>: The profile being followed.", bullet_style))
    story.append(
        Paragraph(
            "Because <code>symmetrical=False</code>, inserting a row (Alice &rarr; Bob) does <i>not</i> create the inverse row (Bob &rarr; Alice).",
            body_style,
        )
    )
    story.append(Spacer(1, 8))

    story.append(Paragraph("C. Constructing the Followed Feed Query", h2_style))
    story.append(
        Paragraph(
            "To display bookmarks published by users that the current user follows, we use a single optimized ORM query:",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "See <code>feed_view</code> in section 3B: <code>user__profile__in=request.user.profile.following.all()</code> "
            "together with <code>is_private=False</code>.",
            body_style,
        )
    )
    story.append(Spacer(1, 14))

    story.append(Paragraph("6. Core Learning Concept #5: HTML File Parsing (BeautifulSoup)", h1_style))
    story.append(
        Paragraph(
            "Every modern browser (Chrome, Firefox, Safari, Edge, Brave) exports bookmarks as an HTML file adhering to the legacy "
            "<b>Netscape Bookmark File Format</b>:",
            body_style,
        )
    )

    code_netscape = """<!DOCTYPE NETSCAPE-Bookmark-file-1>
<DL><p>
    <DT><H3>Engineering</H3>
    <DL><p>
        <DT><A HREF="https://htmx.org" TAGS="web,htmx">HTMX Home</A>
        <DD>High power tools for HTML.
        <DT><A HREF="https://docs.djangoproject.com">Django Docs</A>
    </DL><p>
</DL><p>"""
    story.append(code_box(code_netscape))
    story.append(Spacer(1, 6))

    story.append(Paragraph("A. Why Standard Parsers Fail", h2_style))
    story.append(
        Paragraph(
            "Notice that <code>&lt;DT&gt;</code>, <code>&lt;p&gt;</code> and <code>&lt;DD&gt;</code> are not closed. A strict XML parser rejects this. <code>BeautifulSoup(content, 'html.parser')</code> is lenient and builds a tree that can be searched.",
            body_style,
        )
    )
    story.append(Spacer(1, 6))

    story.append(Paragraph("B. Production Ingestion Engine in bookmarks/importer.py", h2_style))
    story.append(code_box(SNIPPETS["folder"]()))
    story.append(Spacer(1, 6))
    story.append(code_box(SNIPPETS["importer"]()))
    story.append(Spacer(1, 6))
    story.append(
        callout_box(
            '&lt;DD&gt; has no closing tag, so reading all of its text could swallow later bookmarks. recursive=False takes only its own text. Imports are private by default, limited to 1000 links, and run in one transaction.',
            "DOM EXTRACTION TRICK: ",
        )
    )

    story.append(PageBreak())

    story.append(Paragraph("7. Core Learning Concept #6: Scalable Pagination (Paginator)", h1_style))
    story.append(
        Paragraph(
            "Loading thousands of bookmarks into server memory exhausts RAM and causes latency spikes. "
            "Django's <code>Paginator</code> slices database queries lazily using SQL <code>LIMIT</code> and <code>OFFSET</code>.",
            body_style,
        )
    )

    story.append(Paragraph("A. Defensive Pagination in bookmarks/views.py", h2_style))
    code_paginator = """paginator = Paginator(queryset, 10)
page_number = request.GET.get("page", 1)
page_obj = paginator.get_page(page_number)"""
    story.append(code_box(code_paginator))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            '<b>Why get_page() instead of page():</b> <code>page()</code> raises an error for a bad page number. <code>get_page()</code> gives page 1 for a non-number and the last page for a number out of range.',
            body_style,
        )
    )
    story.append(Spacer(1, 8))

    story.append(Paragraph("B. Integrating Pagination with HTMX Swapping", h2_style))
    story.append(
        Paragraph(
            "In <code>templates/bookmarks/partials/bookmark_list.html</code>, pagination links use HTMX:",
            body_style,
        )
    )
    story.append(code_box(SNIPPETS["next_link"]()))
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "Clicking <b>Next</b> triggers an AJAX call that replaces only the cards container, preserving scroll position and header state.",
            body_style,
        )
    )
    story.append(Spacer(1, 14))

    story.append(Paragraph("8. Keyboard Shortcuts & Usability Engineering", h1_style))
    story.append(
        Paragraph(
            "Power users of bookmarking engines (Pinboard, Delicious) rely on keyboard shortcuts. "
            "In <code>templates/base.html</code>, clean vanilla JavaScript binds event listeners:",
            body_style,
        )
    )

    shortcut_table_data = [
        [
            Paragraph("Key", table_header_style),
            Paragraph("Action", table_header_style),
            Paragraph("Engineering Implementation", table_header_style),
        ],
        [
            Paragraph("/", table_cell_bold),
            Paragraph("Focus search input", table_cell_style),
            Paragraph("document.getElementById('search-input').focus(); e.preventDefault();", table_cell_style),
        ],
        [
            Paragraph("n", table_cell_bold),
            Paragraph("Open Add Bookmark modal", table_cell_style),
            Paragraph("toggleModal('new-bookmark-modal'); e.preventDefault();", table_cell_style),
        ],
        [
            Paragraph("?", table_cell_bold),
            Paragraph("Open Keyboard Shortcuts dialog", table_cell_style),
            Paragraph("toggleModal('shortcuts-modal'); e.preventDefault();", table_cell_style),
        ],
        [
            Paragraph("j / k", table_cell_bold),
            Paragraph("Vim-style scroll down / up", table_cell_style),
            Paragraph("window.scrollBy({ top: 120, behavior: 'smooth' });", table_cell_style),
        ],
        [
            Paragraph("Esc", table_cell_bold),
            Paragraph("Close modals / blur search", table_cell_style),
            Paragraph("modal.classList.add('hidden'); document.activeElement.blur();", table_cell_style),
        ],
    ]
    t_sc = Table(shortcut_table_data, colWidths=[60, 160, 284])
    t_sc.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), c_primary),
                ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.5, c_border),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(t_sc)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "<b>Input Isolation Check:</b> The listener checks <code>if (['input', 'textarea', 'select'].includes(activeTag)) return;</code> "
            "so typing the letter 'n' or '/' inside the URL or title input never triggers unintended shortcuts.",
            body_style,
        )
    )

    story.append(PageBreak())

    story.append(Paragraph("9. Viva & Technical Interview Defense Guide", h1_style))
    story.append(
        Paragraph(
            "Here are the top questions examiners and technical interviewers ask about this project, with bulletproof answers:",
            body_style,
        )
    )

    viva_qa = [
        (
            "Security 1: How do you prevent XSS in search highlighting?",
            "User text is escaped before the &lt;mark&gt; tag is added. mark_safe() is never applied to unescaped input.",
        ),
        (
            "Security 2: Can one user delete another user's bookmark?",
            "No. The view looks the bookmark up with both pk and user=request.user, so anyone else gets a 404.",
        ),
        (
            "Security 3: What is an open redirect and how is login protected?",
            "A crafted next= link could send a user to another site after login. url_has_allowed_host_and_scheme() allows only this site.",
        ),
        (
            "Security 4: What is still missing?",
            "Login is rate limited (5 wrong passwords, 15 minutes), but registration is not, and behind a proxy the client IP must be configured.",
        ),
        (
            "Q1: Why did you use HTMX instead of React or Vue?",
            'A React app would need a separate build step, client state and a JSON API. HTMX gives partial page updates from server-rendered HTML, so validation and permission rules stay in Django.',
        ),
        (
            "Q2: How does the server differentiate between a full page request and an HTMX request?",
            'HTMX sends the header HX-Request: true. The django-htmx middleware exposes it as request.htmx. Pinmark returns the partial for normal HTMX requests and the full page for direct visits and history restores.',
        ),
        (
            "Q3: Why did you use Django Q objects instead of multiple .filter() calls?",
            'Arguments to filter() are combined with AND. Search needs title OR description OR url OR tag name, and Q objects with | express that clearly.',
        ),
        (
            "Q4: Why was .distinct() mandatory after the Q object filter?",
            "Because tags is a ManyToManyField, filtering across 'tags__name__icontains' joins the intermediary table and the tag table. "
            "If a bookmark has 3 tags that all match the query, the SQL join returns 3 rows for that single bookmark. "
            ".distinct() ensures that duplicate rows are eliminated at the database level.",
        ),
        (
            "Q5: Why did you set 'symmetrical=False' on the UserProfile following ManyToManyField?",
            "By default, when a ManyToManyField references 'self', Django assumes symmetry (like Facebook friends: if A is friends with B, "
            "B is friends with A). A bookmarking follow system is asymmetrical (like Twitter/GitHub: Alice can follow Bob without Bob following Alice). "
            "Setting symmetrical=False creates directional edges in the database graph.",
        ),
        (
            "Q6: Why is BeautifulSoup necessary for browser bookmark exports instead of a standard XML/HTML parser?",
            'Browser exports leave tags such as &lt;DT&gt;, &lt;p&gt; and &lt;DD&gt; unclosed. A strict XML parser rejects that. BeautifulSoup (using html.parser) builds a tree that can be searched.',
        ),
        (
            "Q7: How did you prevent description text from bleeding into other bookmarks during HTML import?",
            '&lt;DD&gt; is not closed, so get_text() on it could include later content. I use find(string=True, recursive=False) to take only its own text.',
        ),
        (
            "Q8: What is the benefit of paginator.get_page() over paginator.page()?",
            "paginator.page() raises PageNotAnInteger if the page parameter is not a number, and EmptyPage if the number exceeds total pages. "
            "get_page() handles both exceptions internally, gracefully returning page 1 or the last page, preventing 500 server crashes.",
        ),
    ]

    for q, a in viva_qa:
        story.append(Paragraph(f"<b>{q}</b>", h2_style))
        story.append(Paragraph(a, body_style))
        story.append(Spacer(1, 4))

    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1, color=c_border, spaceBefore=6, spaceAfter=10))
    story.append(
        Paragraph(
            "<b>Engineering Invariant:</b> This document was compiled for Muhammad Junaid Warraich "
            "to accompany the Pinmark social bookmarking repository at <code>https://github.com/JunaidWarraich1/django_project-</code>.",
            meta_style,
        )
    )

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Successfully generated PDF: {filename}")


if __name__ == "__main__":
    output_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "Pinmark_Architecture_and_Learning_Guide.pdf",
    )
    create_pdf(output_path)
