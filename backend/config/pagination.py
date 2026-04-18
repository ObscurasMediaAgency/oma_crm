from rest_framework.pagination import PageNumberPagination


class FlexiblePageNumberPagination(PageNumberPagination):
    """
    Erweitert PageNumberPagination um einen konfigurierbaren page_size
    Query-Parameter, damit das Frontend die Seitengröße steuern kann.
    """
    page_size_query_param = 'page_size'
    max_page_size = 1000
