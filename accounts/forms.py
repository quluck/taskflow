from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

class RegisterForm(UserCreationForm):
    phone = forms.CharField(max_length=20, required=False, label='Номер телефона')

    class Meta:
        model = User
        fields = ('username', 'password1', 'password2', 'phone')