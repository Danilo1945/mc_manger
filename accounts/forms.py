from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class SignUpForm(UserCreationForm):
    email = forms.EmailField(max_length=254, required=True,
                             widget=forms.EmailInput(attrs={'class': 'form-control',
                                                            'placeholder': 'tu@email.com'}))

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ('username', 'password1', 'password2'):
            self.fields[field_name].widget.attrs['class'] = 'form-control'
            self.fields[field_name].widget.attrs['placeholder'] = {
                'username': 'Nombre de usuario',
                'password1': 'Contraseña',
                'password2': 'Confirmar contraseña',
            }.get(field_name, '')


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('avatar', 'bio', 'discord_tag', 'dark_mode')
        widgets = {
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'discord_tag': forms.TextInput(attrs={'class': 'form-control'}),
            'dark_mode': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
