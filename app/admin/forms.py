from datetime import date
from flask_wtf import FlaskForm
from wtforms import (StringField, SelectField, DateField, IntegerField,
                     TextAreaField, SubmitField)
from wtforms.validators import DataRequired, Email, Length, Optional, NumberRange, ValidationError
from app.models import User


class AddMemberForm(FlaskForm):
    name = StringField('Full Name', validators=[
        DataRequired(), Length(min=2, max=120)
    ])
    email = StringField('Email Address', validators=[
        DataRequired(), Email()
    ])
    password = StringField('Initial Password', validators=[
        DataRequired(), Length(min=6)
    ])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    plan_id = SelectField('Membership Plan', coerce=int, validators=[DataRequired()])
    join_date = DateField('Start Date (Membership Start)', default=date.today, validators=[DataRequired()])
    status = SelectField('Status', choices=[
        ('active', 'Active'), ('at_risk', 'At Risk'), ('churned', 'Churned')
    ], validators=[DataRequired()])
    weekly_visit_goal = IntegerField('Weekly Visit Goal', default=3,
                                     validators=[NumberRange(min=1, max=14)])
    submit = SubmitField('Save Member')

    def validate_email(self, email):
        user = User.query.filter_by(email=email.data.lower()).first()
        if user:
            raise ValidationError('This email is already registered.')


class EditMemberForm(FlaskForm):
    name = StringField('Full Name', validators=[
        DataRequired(), Length(min=2, max=120)
    ])
    email = StringField('Email Address', validators=[
        DataRequired(), Email()
    ])
    phone = StringField('Phone Number', validators=[Optional(), Length(max=20)])
    plan_id = SelectField('Membership Plan', coerce=int, validators=[DataRequired()])
    join_date = DateField('Join Date', validators=[DataRequired()])
    renewal_date = DateField('Renewal Date', validators=[Optional()])
    status = SelectField('Status', choices=[
        ('active', 'Active'), ('at_risk', 'At Risk'), ('churned', 'Churned')
    ], validators=[DataRequired()])
    weekly_visit_goal = IntegerField('Weekly Visit Goal',
                                     validators=[NumberRange(min=1, max=14)])
    submit = SubmitField('Update Member')


class RetentionActionForm(FlaskForm):
    action_type = SelectField('Action Type', choices=[
        ('discount_offer', '🏷️ Discount Offer'),
        ('reminder', '🔔 Reminder'),
        ('call', '📞 Follow-up Call'),
        ('email', '📧 Email Campaign'),
    ], validators=[DataRequired()])
    message = TextAreaField('Message / Notes', validators=[
        DataRequired(), Length(min=10, max=1000)
    ])
    submit = SubmitField('Send Retention Action')

