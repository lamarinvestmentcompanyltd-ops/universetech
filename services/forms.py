from datetime import date, timedelta

from django import forms

from .models import ServiceBooking


class BookingForm(forms.ModelForm):
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))  # honeypot

    class Meta:
        model = ServiceBooking
        fields = ["name", "email", "phone", "company", "preferred_date", "preferred_slot", "meeting_type", "notes"]
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "Full name", "autocomplete": "name"}),
            "email": forms.EmailInput(attrs={"placeholder": "you@example.com", "autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"placeholder": "+250 7XX XXX XXX", "autocomplete": "tel"}),
            "company": forms.TextInput(attrs={"placeholder": "Company or organization (optional)", "autocomplete": "organization"}),
            "preferred_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Goals, features, deadline, anything that helps us prepare."}),
        }

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        today = date.today()
        self.fields["preferred_date"].widget.attrs.update(
            min=today.isoformat(), max=(today + timedelta(days=ServiceBooking.MAX_DAYS_AHEAD)).isoformat())
        self.fields["preferred_date"].label = "Preferred date"
        self.fields["preferred_slot"].label = "Preferred time"
        self.fields["meeting_type"].label = "How should we meet?"

    def clean_preferred_date(self):
        d = self.cleaned_data["preferred_date"]
        if d < date.today():
            raise forms.ValidationError("Please choose today or a later date.")
        if d > date.today() + timedelta(days=ServiceBooking.MAX_DAYS_AHEAD):
            raise forms.ValidationError(f"Please choose a date within the next {ServiceBooking.MAX_DAYS_AHEAD} days.")
        return d
