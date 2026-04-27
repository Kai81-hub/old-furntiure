from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, MultipleFileField
from wtforms import (
    StringField, PasswordField, BooleanField, TextAreaField, SubmitField,
    SelectField, DecimalField, IntegerField, EmailField,
)
from wtforms.validators import DataRequired, Email, Length, EqualTo, Optional, NumberRange, Regexp


PHONE_RE = r"^[0-9+\-\s]{7,20}$"


class LoginForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6, max=128)])
    remember = BooleanField("Remember me")
    submit = SubmitField("Sign in")


class RegisterForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(min=2, max=120)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=255)])
    phone = StringField("Phone", validators=[Optional(), Regexp(PHONE_RE)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Create account")


class ForgotForm(FlaskForm):
    email = EmailField("Email", validators=[DataRequired(), Email()])
    submit = SubmitField("Send reset link")


class ResetForm(FlaskForm):
    password = PasswordField("New password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm = PasswordField("Confirm", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Update password")


class ForceChangeForm(ResetForm):
    current_password = PasswordField("Current password", validators=[DataRequired()])


class ContactForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=120)])
    phone = StringField("Phone", validators=[DataRequired(), Regexp(PHONE_RE)])
    email = EmailField("Email", validators=[Optional(), Email()])
    message = TextAreaField("Message", validators=[DataRequired(), Length(max=1500)])
    submit = SubmitField("Send")


class InquiryForm(FlaskForm):
    name = StringField("Your name", validators=[DataRequired(), Length(max=120)])
    phone = StringField("Phone", validators=[DataRequired(), Regexp(PHONE_RE)])
    email = EmailField("Email", validators=[Optional(), Email()])
    pincode = StringField("Pincode", validators=[Optional(), Length(max=10)])
    notes = TextAreaField("Notes", validators=[Optional(), Length(max=800)])
    submit = SubmitField("Request quote")


class CategoryForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=100)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=600)])
    image = FileField("Image", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp"])])
    is_active = BooleanField("Active", default=True)
    submit = SubmitField("Save")


class ProductForm(FlaskForm):
    name = StringField("Name", validators=[DataRequired(), Length(max=180)])
    sku = StringField("SKU", validators=[Optional(), Length(max=40)])
    category_id = SelectField("Category", coerce=int, validators=[DataRequired()])
    price = DecimalField("Price (INR)", validators=[DataRequired(), NumberRange(min=0)])
    mrp = DecimalField("MRP (optional)", validators=[Optional(), NumberRange(min=0)])
    material = StringField("Material", validators=[Optional(), Length(max=120)])
    dimensions = StringField("Dimensions", validators=[Optional(), Length(max=120)])
    color = StringField("Color", validators=[Optional(), Length(max=60)])
    short_description = StringField("Short description", validators=[Optional(), Length(max=280)])
    description = TextAreaField("Description", validators=[Optional(), Length(max=4000)])
    availability = SelectField(
        "Availability",
        choices=[("In Stock", "In Stock"), ("Made to Order", "Made to Order"), ("Out of Stock", "Out of Stock")],
    )
    is_featured = BooleanField("Featured")
    is_active = BooleanField("Active", default=True)
    images = MultipleFileField("Images", validators=[Optional(), FileAllowed(["jpg", "jpeg", "png", "webp"])])
    submit = SubmitField("Save product")


class StaffForm(FlaskForm):
    full_name = StringField("Full name", validators=[DataRequired(), Length(max=120)])
    email = EmailField("Email", validators=[DataRequired(), Email()])
    phone = StringField("Phone", validators=[Optional(), Regexp(PHONE_RE)])
    password = PasswordField("Temporary password", validators=[DataRequired(), Length(min=8)])
    submit = SubmitField("Create staff")


class OrderStatusForm(FlaskForm):
    status = SelectField("Status", choices=[])
    courier_tracking = StringField("DTDC tracking", validators=[Optional(), Length(max=80)])
    notes = TextAreaField("Internal notes", validators=[Optional(), Length(max=800)])
    submit = SubmitField("Update")


class ReturnDecisionForm(FlaskForm):
    status = SelectField("Decision", choices=[])
    decision_notes = TextAreaField("Notes", validators=[Optional(), Length(max=800)])
    submit = SubmitField("Save")


class ReturnRequestForm(FlaskForm):
    order_code = StringField("Order ID", validators=[DataRequired(), Length(max=20)])
    reason = TextAreaField("Reason", validators=[DataRequired(), Length(min=10, max=1000)])
    submit = SubmitField("Submit request")


class SettingsForm(FlaskForm):
    whatsapp_number = StringField("WhatsApp number (with country code)", validators=[DataRequired()])
    phone_number = StringField("Phone", validators=[DataRequired()])
    email_address = EmailField("Email", validators=[DataRequired(), Email()])
    address = TextAreaField("Showroom address", validators=[DataRequired()])
    hours = StringField("Hours", validators=[DataRequired()])
    map_url = StringField("Google Maps URL", validators=[Optional()])
    submit = SubmitField("Save settings")
