
from app.schemas import ProductIdea


def create_product_draft(idea: ProductIdea) -> dict:

    if idea.language == "ka":
        title = f"{idea.topic} — პრაქტიკული გზამკვლევი"

        description = (
            f"პრაქტიკული ციფრული პროდუქტი თემაზე: "
            f"{idea.topic}"
        )

        content = f"""# {title}

## შესავალი

ეს გზამკვლევი შექმნილია {idea.audience}-ისთვის.

## ძირითადი საკითხები

1. {idea.topic}-ის გაცნობა.
2. მიზნების განსაზღვრა.
3. პრაქტიკული ნაბიჯების დაგეგმვა.
4. შედეგების შეფასება.

## პრაქტიკული დავალება

ჩაწერეთ თქვენი მიზნები და შეადგინეთ მოქმედების გეგმა.

## დასკვნა

გამოიყენეთ ეს მასალა ეტაპობრივად.
"""

    else:
        title = f"{idea.topic} — Practical Guide"

        description = (
            f"A digital product about {idea.topic} "
            f"created for {idea.audience}."
        )

        content = f"""# {title}

## Introduction

This guide is designed for {idea.audience}.

## Main Topics

1. Understanding {idea.topic}.
2. Defining clear goals.
3. Planning practical steps.
4. Measuring results.

## Practical Exercise

Write down your goals and create an action plan.

## Conclusion

Use this guide step by step.
"""

    prices = {
        "guide": 9.0,
        "checklist": 4.0,
        "planner": 7.0,
        "worksheet": 5.0,
        "template": 8.0
    }

    return {
        "title": title,
        "topic": idea.topic,
        "audience": idea.audience,
        "format": idea.format,
        "language": idea.language,
        "description": description,
        "content_markdown": content,
        "suggested_price_usd": prices[idea.format],
        "status": "draft"
    }
