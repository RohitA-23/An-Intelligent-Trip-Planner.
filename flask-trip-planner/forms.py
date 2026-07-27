from flask_wtf import FlaskForm
from wtforms import StringField, BooleanField, IntegerField, SubmitField, SelectField, TextAreaField, DecimalField
from wtforms.validators import DataRequired, Email, Length, Regexp

class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    name = StringField('Full name', validators=[DataRequired(), Length(min=2)])
    mobile_number = StringField('Mobile Number', validators=[
        DataRequired(),
        Length(min=10, max=15),
        # Ensures format is digits, possibly starting with a '+'
        Regexp(r'^\+?\d{10,15}$', message="Invalid mobile number format. Use country code, e.g., +91XXXXXXXXXX.") 
    ])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    mobile_number = StringField('Mobile Number', validators=[
        DataRequired(),
        Length(min=10, max=15),
        Regexp(r'^\+?\d{10,15}$', message="Invalid mobile number format.")
    ])
    submit = SubmitField('Send OTP')
    
class PreferenceForm(FlaskForm):
    budget = IntegerField('Budget (approx)', validators=[DataRequired()])
    interests = StringField('Interests (comma separated)')
    travel_style = SelectField('Travel style', choices=[('relaxed','Relaxed'),('adventure','Adventure'),('luxury','Luxury')])
    submit = SubmitField('Save Preferences')

class ExpenseForm(FlaskForm):
    amount = DecimalField('Amount', validators=[DataRequired()])
    currency = StringField('Currency', validators=[DataRequired(), Length(min=3, max=4)])
    category = StringField('Category')
    note = TextAreaField('Note')
    submit = SubmitField('Add Expense')