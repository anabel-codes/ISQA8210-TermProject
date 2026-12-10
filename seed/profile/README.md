# Carlos's demonstration portrait

I used the site owner's approved AI-edited portrait for Carlos Kosala, the fictional broker in this course project. The reference was the owner-supplied file photo-1581455527083-9d62f3f5ae01.png. This portrait does not depict an actual CK Real Estate broker. Property listing photographs remain real stock images.

The final edit keeps a moderately broad adult build and natural head-to-body proportions, with a wider upper-body framing, navy jacket and blue shirt. The owner approved this version on December 10, 2026. I used the built-in image generator with the original photograph as its edit target.

Final prompt: Create a fictional Mexican broker around age 45 from the supplied reference, preserve natural head-to-body proportions, pull the camera back to an upper-body portrait, keep moderately broad shoulders, short dark hair, a neat beard, natural smile, navy blazer, blue shirt and neutral gray wall. Avoid a tight headshot, oversized head, excessive weight, text and logos.

After backing up database and media, preview and apply:

```bash
python manage.py install_demo_portrait
python manage.py install_demo_portrait --apply
```

The command uses the profile form's JPEG/PNG validator and square-image processor. It preserves the existing contact details, adds the AI disclosure and records an audit entry. An existing portrait is preserved; use the profile editor to review a later replacement.
