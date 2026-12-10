"""Reviewed descriptions for fictional samples, shared by local updates and seeders."""
from html import escape


DEMO_NOTE = (
    "This is a fictional demonstration listing. The stock photographs are illustrative "
    "and do not show this address."
)

DESCRIPTIONS = {
    "4812 Underwood Avenue": (
        "Original woodwork and a fireplace give this Happy Hollow Tudor its character. Built in 1929, the home has four bedrooms and two and a half bathrooms across 2,640 square feet.",
        "A full basement adds another area of the home to explore. Outside, mature trees surround the property, and a detached two-car garage provides covered parking.",
    ),
    "6107 Maple Street": (
        "This Benson ranch has three bedrooms and two bathrooms within 1,450 square feet. Single-level living is paired with a finished basement, giving the home separate spaces across its two levels.",
        "The backyard is fenced, and the attached garage has space for two cars. Central air is included. The home was built in 1936.",
    ),
    "1450 Jones Street, Unit 4": (
        "Unit 4 on Jones Street has two bedrooms and two bathrooms across 1,180 square feet in Downtown Omaha. The building has an elevator and secure entry.",
        "In-unit laundry and assigned parking are part of the listing, with restaurants within walking distance. The property record lists one garage space.",
    ),
    "10230 Rockbrook Road": (
        "This Rockbrook townhome has three bedrooms and two and a half bathrooms across 1,820 square feet. A private patio provides outdoor space alongside the home.",
        "An attached two-car garage, a laundry room and central air are included. Shops are within walking distance.",
    ),
    "5021 Izard Street": (
        "At 5021 Izard Street, original woodwork and a fireplace are among the details of this Happy Hollow Tudor. The home has three bedrooms, two bathrooms and 2,100 square feet.",
        "A full basement provides additional space to explore during a viewing. Mature trees are part of the setting, and the detached garage accommodates two cars. The home dates to 1957.",
    ),
    "2416 South 108th Street": (
        "This three-bedroom ranch in Rockbrook combines single-level living with a finished basement. The home has two bathrooms and 1,640 square feet, with central air.",
        "A fenced backyard provides enclosed outdoor space. The attached garage has room for two cars. Built in 1964, the property is on South 108th Street.",
    ),
    "1101 Harney Street, Unit 7B": (
        "This Downtown condominium has one bedroom and one bathroom in an 860-square-foot home. Secure entry and an elevator serve the building.",
        "The unit has its own laundry, with assigned parking and one garage space recorded in the listing. Restaurants are within walking distance of the Harney Street address.",
    ),
    "6320 Binney Street": (
        "A private patio and an attached two-car garage are part of this two-bedroom Benson townhome. Inside, the home has one and a half bathrooms across 1,300 square feet.",
        "The listing includes a laundry room and central air. Shops are within walking distance, and the home was built in 1978.",
    ),
    "118 North 52nd Street": (
        "With four bedrooms and three bathrooms, this Happy Hollow ranch has 2,380 square feet. Single-level living is complemented by a finished basement.",
        "The home has central air and an attached two-car garage. A fenced backyard provides enclosed outdoor space. The property was built in 1985.",
    ),
    "5914 Military Avenue": (
        "This four-bedroom Tudor in Benson has original woodwork and a fireplace. The home has two bathrooms and 2,050 square feet, with a full basement also recorded in the listing.",
        "Mature trees are part of the property, and a detached two-car garage provides covered parking. The recorded construction year is 1992.",
    ),
    "11815 Poppleton Avenue": (
        "Two living levels and a lower-level family room are central to this split-entry home in Rockbrook. Four bedrooms and two bathrooms sit within its recorded 1,960 square feet.",
        "An attached two-car garage connects to the home, while a fenced backyard provides enclosed outdoor space. The property was built in 1999.",
    ),
    "7315 Hickory Lane": (
        "This single-level brick ranch in Benson has three bedrooms and two bathrooms across 1,450 square feet. A fireplace anchors the living room, and the kitchen has been updated.",
        "Outside, the fenced backyard sits within an 8,200-square-foot lot. An attached two-car garage provides covered parking. The home was built in 1962.",
    ),
    "4120 Chandler Place": (
        "Hardwood floors and original woodwork are among the details of this 1931 Tudor in Happy Hollow. The home has four bedrooms and two and a half bathrooms across 2,640 square feet, with a fireplace in the living space.",
        "A landscaped front yard and mature trees are part of the 9,600-square-foot property. The listing includes one garage space.",
    ),
    "906 Larimore Court": (
        "This brick townhome in Rockbrook has two bedrooms and one and a half bathrooms across 1,300 square feet. A bright kitchen and open living room form the main living space.",
        "A private patio provides an outdoor area. The home also has a laundry room, central air and an attached one-car garage. It was built in 1998.",
    ),
    "11540 Oakmont Circle": (
        "This Rockbrook split-entry has an open main level and a separate lower-level family room. Four bedrooms and two bathrooms sit within the home's 1,960 square feet, and a fireplace is included.",
        "The property occupies a 10,400-square-foot lot and has an attached two-car garage. The home was built in 1978.",
    ),
    "9001 QA Demo Lane": (
        "This Millard ranch has three bedrooms and two bathrooms across 1,540 square feet. The listing records a fenced backyard and two garage spaces.",
    ),
}


def demo_description(address):
    """Return the reviewed paragraphs and a small italic disclosure for a known sample."""
    paragraphs = "".join(f"<p>{escape(text)}</p>" for text in DESCRIPTIONS[address])
    return paragraphs + f"<p><small><em>{escape(DEMO_NOTE)}</em></small></p>"
