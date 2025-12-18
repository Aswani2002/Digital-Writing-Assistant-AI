from django import forms

class SummarizeForm(forms.Form):
    text = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Enter text here...'}),
        required=False
    )
    file = forms.FileField(
        required=False,
        widget=forms.ClearableFileInput(attrs={'class': 'form-control', 'accept': '.pdf,.docx,.txt,.mp4,.mpeg,.mov,.avi,.mp3,.wav'})
    )
    youtube_url = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'Paste YouTube Link...'})
    )
    summary_length = forms.ChoiceField(
        choices=[('short', 'Short'), ('medium', 'Medium'), ('long', 'Long')],
        initial='medium',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    summary_format = forms.ChoiceField(
        choices=[('paragraph', 'Paragraph'), ('bullets', 'Key Points')],
        initial='paragraph',
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    summary_tone = forms.ChoiceField(
        choices=[('standard', 'Standard'), ('academic', 'Academic')],
        initial='standard',
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    def clean(self):
        cleaned_data = super().clean()
        text = cleaned_data.get("text")
        file = cleaned_data.get("file")
        youtube_url = cleaned_data.get("youtube_url")

        if not text and not file and not youtube_url:
            raise forms.ValidationError("Please provide text, a file, or a YouTube URL.")
        
        return cleaned_data
