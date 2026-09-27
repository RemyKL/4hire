from django.urls import path
from . import views
urlpatterns = [
    path('', views.index, name='cart.index'),
    path('cart/add/<int:id>/', views.add, name='cart.add'),
    path('cart/remove/<int:id>/', views.remove, name='cart.remove')

]