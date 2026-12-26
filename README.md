# قناة كرتون: شخصيات 2.5D وبيئات 3D

## التشغيل على GitHub
Actions ← render ← Run workflow ← اختار المشهد، وبعد ما يخلص نزّل video من Artifacts.

| الاختيار | الناتج |
|---|---|
| rig | الشخصية بمفاصل وأصابع، 10 ثواني |
| idle | الشخصية واقفة والكاميرا بتقرب، 5 ثواني |
| running | جري بستايل مسطح، 8 ثواني |
| integrate | **الأساسي:** شخصية 2.5D جوه بيئة 3D، 4 ثواني |

## الملفات
- `rig.py`: الشخصية بالمفاصل والإيدين. الحركات في قائمة `keys`
- `bg.py`: الشارع 3D (Blender)
- `c.py`: لقطة الوقوف، وبتستخدم رسم `r.py`
- `r.py`: الرسم القديم ومشهد الجري
- `integrate.py`: دمج الشخصية 2.5D في مشهد Blender
- `hero3d.py`: تجربة قديمة، مش مستخدمة

## التشغيل على الجهاز
محتاج Python 3.13 وFFmpeg:

    pip install -r requirements.txt
    python bg.py 100 32 bg.png
    python rig.py

## الاتجاه المعتمد
شخصيات 2.5D مسطحة بمفاصل وتعبيرات، وبيئات 3D حقيقية في Blender. مفيش شخصيات 3D مجسمة.

## ملاحظات لأي مساعد هيكمل الشغل
- الهدف: قناة يوتيوب، شخصيات مسطحة بخط كحلي داخل أماكن 3D.
- البطل: شعر أزرق مدبب، بشرة فاتحة مزرقة، هودي أسود بخطوط بنفسجي، رباط تركواز، بنطلون أسود، كوتشي أبيض وأسود.
- أوضاع الذراع في `rig.py`: (الكتف، الكوع، الرسغ، ثني الأصابع، فتحها).
- ثني الأصابع: [إبهام، سبابة، وسطى، خنصر]، 0 مفرود و1 مقفول.
- المطلوب بعد كده: مشي وجري بالهيكل، رسم من الجنب والضهر، مزامنة البق مع الصوت، أماكن وشخصيات جديدة.
- اعملوا شخصياتكم بشكل مميز، ومتنقلوش شخصيات قنوات تانية.

## الشخصية المعتمدة: character.py
سماوي متدرج، من غير شعر، براس مربع مدوّر، ولبس البطل (هودي أسود وبنفسجي).

    from character import draw_hero
    img = draw_hero(t=0.4, expression="happy", motion="wave")

- التعبيرات: neutral, happy, angry, surprised, sad, confused, thinking, sleepy
- الحركات: idle, walk, run, wave, point, thumbs_up, think, talk, sit, hold
- المناظر: front, side, back (المنظر الجانبي: وقوف ومشي وجري وكلام بس، والخلفي من غير sit و hold)
- البق: viseme = A, E, I, O, U, M, F, rest. والتوقيت بـ lipsync(cues, t) وبيتكتب يدوي
- مسك الأشياء: motion="hold" مع prop = book, phone, ball (منظر أمامي)
- integrate.py بيستخدم الشخصية دي
- الشكل لسه ماتراجعش بالعين (اتكتب من غير رندر)

- لبس مختلف: outfit = hero, forest, brick (ضيفوا ألوان في OUTFITS)
- الحواجب كل واحد لوحده: brows=(شمال, يمين) والموجب لفوق (منظر أمامي)

## العيون والحواجب (hero_style.py)

    from hero_style import draw_hero
    draw_hero(expression="sad", eyes={"eye_shape": "round", "brow_thickness": 1.3})

المفاتيح: eye_color, outline_color, brow_color, highlight_color, highlight_size, highlight_pos, eye_shape, eye_size, brow_shape, brow_thickness
التعبيرات fear و doubt مضافين. التحكم الكامل في المنظر الأمامي، والجانبي بياخد لون العين والحاجب بس.
