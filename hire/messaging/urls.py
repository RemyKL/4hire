from django.urls import path

from . import views

app_name = 'messaging'

urlpatterns = [
    path('', views.inbox, name='inbox'),
    path('new/<int:user_id>/', views.start, name='start'),
    path('email/<int:user_id>/', views.email_candidate, name='email'),
    path('<int:conversation_id>/', views.thread, name='thread'),
]
