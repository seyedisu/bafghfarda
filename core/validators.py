from django.core.exceptions import ValidationError
from PIL import Image


class AspectRatioValidator:
    """Only accept images with a fixed width:height ratio (default 16:9).

    Existing stored files (_committed=True) are not checked, so old posts
    can still be edited without replacing their image.
    """

    def __init__(self, ratio_w=16, ratio_h=9, tolerance=0.02):
        self.ratio_w = ratio_w
        self.ratio_h = ratio_h
        self.tolerance = tolerance

    def __call__(self, value):
        if getattr(value, "_committed", False):
            return

        try:
            value.seek(0)
            with Image.open(value) as image:
                width, height = image.size
            value.seek(0)
        except Exception:
            raise ValidationError("فایل انتخاب‌شده یک تصویر معتبر نیست.")

        expected = self.ratio_w / self.ratio_h
        actual = width / height

        if abs(actual - expected) > expected * self.tolerance:
            raise ValidationError(
                "نسبت تصویر باید %s:%s افقی باشد. اندازه تصویر شما %s×%s است."
                % (self.ratio_w, self.ratio_h, width, height)
            )

    def deconstruct(self):
        return (
            'core.validators.AspectRatioValidator',
            [self.ratio_w, self.ratio_h],
            {"tolerance": self.tolerance},
        )


class MaxSizeValidator:
    def __init__(self, limit_kb):
        self.limit_kb = limit_kb

    def __call__(self, value):
        if value.size > self.limit_kb * 1024:
            raise ValidationError(f"حداکثر حجم {self.limit_kb} کیلوبایت است")

    def deconstruct(self):
        return (
            'core.validators.MaxSizeValidator',
            [self.limit_kb],
            {}
        )
