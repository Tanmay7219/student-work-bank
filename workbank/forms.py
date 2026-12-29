from django import forms
from django.contrib.auth.models import User

from .models import Application, Job, Message, Profile, Review


class RegisterForm(forms.Form):
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES, initial=Profile.ROLE_STUDENT)
    full_name = forms.CharField(max_length=120, required=False)
    email = forms.EmailField(max_length=254)
    password = forms.CharField(widget=forms.PasswordInput, min_length=6)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class LoginForm(forms.Form):
    email = forms.EmailField(max_length=254)
    password = forms.CharField(widget=forms.PasswordInput)


class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = [
            'title',
            'category',
            'deadline',
            'description',
            'skills_required',
            'location',
            'work_mode',
            'duration',
            'compensation',
            'payment_type',
        ]
        widgets = {
            'deadline': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 6}),
        }

    def clean_compensation(self):
        value = self.cleaned_data['compensation']
        if value is not None and value <= 0:
            raise forms.ValidationError('Compensation must be greater than zero.')
        return value


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ['cover_note', 'portfolio_url']
        widgets = {
            'cover_note': forms.Textarea(attrs={'rows': 4}),
        }


class ProfileEditForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = [
            'display_name',
            'headline',
            'bio',
            'location',
            'skills',
            'avatar_url',
            'avatar_file',
            'education_school',
            'education_degree',
            'graduation_year',
            'coursework',
            'availability_weekdays',
            'availability_weekends',
            'max_hours_per_week',
            'hourly_rate',
            'company_name',
            'company_industry',
            'company_website',
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
        }


class ReviewForm(forms.ModelForm):
    rating = forms.IntegerField(min_value=1, max_value=5, initial=5)

    class Meta:
        model = Review
        fields = ['rating', 'title', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 3}),
        }


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['body']
        widgets = {
            'body': forms.Textarea(attrs={'rows': 3}),
        }
