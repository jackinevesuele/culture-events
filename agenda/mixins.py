class DataMixin:
    """Общий заголовок, пагинация и контекст для существующих шаблонов."""

    title = "Культурный маршрут"
    paginate_by = 6

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.title
        if context.get("page_obj") is not None:
            context["page"] = context["page_obj"]
        return context

    def paginate_queryset(self, queryset, page_size):
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return paginator, page, page.object_list, page.has_other_pages()
