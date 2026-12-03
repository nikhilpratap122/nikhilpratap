from django import forms
from django.core.validators import RegexValidator

class RegistrationForm(forms.Form):
    name = forms.CharField(
        max_length=50,
        label='Student Name',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your Name'}),
    )
    roll_number = forms.CharField(
        max_length=10,
        label='Roll Number',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your Roll Number'}),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Enter your Email'}),
    )
    phone = forms.CharField(
        max_length=10,
        label='Phone Number',
        validators=[
            RegexValidator(
                regex=r'^[0-9]\d{9}$',
                message='Phone number must be 10 digits and start with a digit between 0-9.',
            )
        ],
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter your Phone Number'}),
    )

    department = forms.ChoiceField(
        label = 'Department',
        choices = [
            ('', 'Select Department'),
            ('CSE', 'Computer Science and Engineering'),
            ('ECE', 'Electronics and Communication Engineering'),
            ('ME', 'Mechanical Engineering'),
            ('CE', 'Civil Engineering'),
            ('EE', 'Electrical Engineering'),
        ],
        widget = forms.Select(attrs={'class': 'form-control'})
    )

    semester = forms.ChoiceField(
        label = 'Semester', 
        choices = [
            ('', 'Select Semester'),
            ('1', '1st Semester'),
            ('2', '2nd Semester'),
            ('3', '3rd Semester'),
            ('4', '4th Semester'),
            ('5', '5th Semester'),
            ('6', '6th Semester'),
            ('7', '7th Semester'),
            ('8', '8th Semester'),
        ],
        widget = forms.Select(attrs={'class': 'form-control'})
    )

    def clean_name(self):
        name = ' '.join(self.cleaned_data['name'].split())
        if not name or not name.replace(' ', '').isalpha():
            raise forms.ValidationError(
                'Name should only contain alphabets and spaces.'
            )
        return name.title()