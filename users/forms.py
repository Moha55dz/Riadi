from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, StudentProfile
from .choices import WILAYA_CHOICES

class StudentSignupForm(UserCreationForm):
    grade_level = forms.IntegerField(min_value=1, max_value=12, initial=1, label="المستوى الدراسي (1-12)")
    wilaya = forms.ChoiceField(choices=WILAYA_CHOICES, label="اختيار الولاية (selectionner wilaya)")
    accept_policies = forms.BooleanField(
        required=True,
        error_messages={
            'required': 'You must accept the policies to create an account.'
        },
        label="I agree to the Privacy Policy, Terms of Service, Cookie Policy, and Acceptable Use Policy."
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = "اسم المستخدم"
        self.fields['email'].label = "البريد الإلكتروني"
        # UserCreationForm uses password1 and password2
        if 'password1' in self.fields:
            self.fields['password1'].label = "كلمة المرور"
        if 'password2' in self.fields:
            self.fields['password2'].label = "تأكيد كلمة المرور"

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Roles.STUDENT
        if commit:
            user.save()
            StudentProfile.objects.create(
                user=user,
                grade_level=self.cleaned_data.get('grade_level'),
                wilaya=self.cleaned_data.get('wilaya')
            )
        return user
