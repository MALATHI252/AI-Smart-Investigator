from django.urls import path
from . import views
urlpatterns = [
    path('health/', views.home, name='health'),
    path('documents/upload/', views.upload_document, name='upload_document'),
    path('documents/', views.document_list, name='document_list'),
    path('documents/search/', views.search_documents, name='search_documents'),
    path('calculator/', views.calculator_api, name='calculator'),
    path('web-search/', views.web_search_api, name='web_search'),
    path('investigate/', views.investigate, name='investigate'),
    path(
    'documents/<int:document_id>/delete/',
    views.delete_document,
    name='delete_document'
),
]