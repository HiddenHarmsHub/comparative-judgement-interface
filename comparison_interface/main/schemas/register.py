from marshmallow import RAISE, Schema, ValidationError, fields, pre_load, validate, validates_schema
from sqlalchemy import Boolean, Date, DateTime, Integer, String


class ParticipantSchemaFactory:
    """Build a participant write schema from reflected SQLAlchemy columns.

    Every reflected participant column is writable by default, except the
    explicitly named system-managed fields.
    """

    SYSTEM_FIELDS = {
        "participant_id": fields.Int(dump_only=True),
        "created_date": fields.DateTime(dump_only=True),
        "completed_cycles": fields.Int(dump_only=True),
    }

    @classmethod
    def build_from_table(cls, table, require_ethics_acceptance=False):
        """Return a Marshmallow schema class based on a reflected table.

        SQL column nullability supplies the required/optional rule and string
        column lengths supply maximum-length validation.

        Args:
            table (sqlalchemy.Table): Reflected `participant` table.
            require_ethics_acceptance (bool): Determine whether ethics agreement should be requireed.

        Returns:
            type[marshmallow.Schema]: A configured schema class for the registration  end point.

        Raises:
            ValueError: If ethics acceptance is required but its column is absent, or is not represented by a
            Boolean SQL column.
        """
        attrs = {
            "Meta": type("Meta", (), {"unknown": RAISE}),
            **cls.SYSTEM_FIELDS,
        }
        nullable_integer_fields = set()

        for column in table.columns:
            if column.name in cls.SYSTEM_FIELDS or column.name == "group_ids":
                continue
            attrs[column.name] = cls._field_for_column(column)
            if column.nullable and isinstance(column.type, Integer):
                nullable_integer_fields.add(column.name)

        def normalize_blank_nullable_integers(self, data, **kwargs):
            """Convert blank integer field form values to None before validation."""
            normalized = data.copy()
            for field_name in nullable_integer_fields:
                value = normalized.get(field_name)
                if isinstance(value, str) and value.strip() == '':
                    normalized[field_name] = None
            return normalized

        attrs["normalize_blank_nullable_integers"] = pre_load(normalize_blank_nullable_integers)

        if require_ethics_acceptance:
            ethics_column = table.columns.get("accepted_ethics_agreement")
            if ethics_column is None:
                raise ValueError("Ethics acceptance is required but accepted_ethics_agreement is not in the table.")

            def validate_ethics_acceptance(self, data, **kwargs):
                """Require the configured ethics checkbox to be accepted.

                Args:
                    data (dict): Individually validated participant values.
                    **kwargs: Additional Marshmallow validator arguments.

                Raises:
                    ValidationError: If the ethics checkbox is not truthy.
                """
                if not data.get("accepted_ethics_agreement"):
                    raise ValidationError(
                        {"accepted_ethics_agreement": ["Ethics agreement must be accepted to register."]}
                    )

            attrs["validate_ethics_acceptance"] = validates_schema(validate_ethics_acceptance)

        return type("ParticipantWriteSchema", (Schema,), attrs)

    @staticmethod
    def _field_for_column(column):
        """Create the Marshmallow input field corresponding to one SQL column.

        Args:
            column (sqlalchemy.Column): A non-system reflected participant column.

        Returns:
            marshmallow.fields.Field: Input field with type, nullability, and string-length constraints inferred
            from the SQL column.
        """
        options = {
            "required": not column.nullable,
            "allow_none": column.nullable,
        }

        if isinstance(column.type, Boolean):
            return fields.Bool(**options)
        if isinstance(column.type, Integer):
            return fields.Int(**options)
        if isinstance(column.type, DateTime):
            return fields.DateTime(**options)
        if isinstance(column.type, Date):
            return fields.Date(**options)
        if isinstance(column.type, String):
            max_length = getattr(column.type, "length", None)
            if max_length is not None:
                options["validate"] = validate.Length(max=max_length)
            return fields.Str(**options)

        # Dynamic participant fields should normally use one of the types
        # above. Treat an unrecognised column type as text rather than passing
        # an unchecked value through to the database.
        return fields.Str(**options)
