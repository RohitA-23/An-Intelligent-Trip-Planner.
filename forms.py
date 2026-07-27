from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, IntegerField, SubmitField, SelectField, TextAreaField, DecimalField
from wtforms.validators import DataRequired, Email, Length

class RegistrationForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    name = StringField('Full name', validators=[DataRequired(), Length(min=2)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    submit = SubmitField('Register')

class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired()])
    remember = BooleanField('Remember')
    submit = SubmitField('Login')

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
