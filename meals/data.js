// Meal Prep data. Everything the app knows lives here.
// ITEMS: one entry per thing you buy.
//   u: unit the recipes use ('g' = grams, anything else is a count like eggs or cloves)
//   p, k: protein (g) and calories per 100 g when u is 'g', otherwise per 1 unit. USDA averages.
//   w, t: Walmart and Target [price, package size in u, checked online?, package label]
//   have: 1 = starts as "already have it" on the shopping list (pantry staples)
const W=q=>'https://www.walmart.com/search?q='+encodeURIComponent(q);
const T=q=>'https://www.target.com/s?searchTerm='+encodeURIComponent(q);
const ITEMS={
 // Meat & fish
 chkb:{n:'Chicken breast, boneless skinless',g:'Meat & fish',u:'g',p:22.5,k:120,w:[9.27,1361,0,'3 lb pack'],t:[11.97,1361,0,'3 lb pack'],q:'boneless skinless chicken breast'},
 chkt:{n:'Chicken thighs, boneless skinless',g:'Meat & fish',u:'g',p:19.7,k:121,w:[10.23,1361,1,'about 3 lb tray'],t:[9.98,907,1,'2 lb, $4.99/lb'],q:'boneless skinless chicken thighs'},
 tky:{n:'Ground turkey 93% lean',g:'Meat & fish',u:'g',p:18.7,k:150,w:[5.48,454,0,'1 lb'],t:[5.79,454,0,'1 lb'],q:'ground turkey 93% lean'},
 sal:{n:'Atlantic salmon fillets, frozen',g:'Meat & fish',u:'g',p:20.4,k:208,w:[14.97,907,0,'2 lb bag'],t:[16.99,907,0,'2 lb bag'],q:'frozen atlantic salmon fillets'},
 // Eggs & dairy
 egg:{n:'Large eggs',g:'Eggs & dairy',u:'egg',p:6.3,k:72,w:[3.97,18,0,'18 ct'],t:[4.29,18,0,'18 ct'],q:'large eggs 18 count'},
 yogw:{n:'Greek yogurt, whole milk, plain',g:'Eggs & dairy',u:'g',p:9,k:97,w:[3.93,907,1,'32 oz'],t:[3.69,907,1,'32 oz'],q:'whole milk plain greek yogurt 32 oz'},
 yogn:{n:'Greek yogurt, nonfat, plain',g:'Eggs & dairy',u:'g',p:10.3,k:59,w:[3.93,907,0,'32 oz'],t:[3.69,907,0,'32 oz'],q:'nonfat plain greek yogurt 32 oz'},
 cot:{n:'Cottage cheese, 2%',g:'Eggs & dairy',u:'g',p:11,k:84,w:[3.12,680,0,'24 oz'],t:[3.29,680,0,'24 oz'],q:'2% cottage cheese 24 oz'},
 milk:{n:'Milk, 2%',g:'Eggs & dairy',u:'g',p:3.3,k:50,w:[2.12,1950,0,'half gallon'],t:[2.39,1950,0,'half gallon'],q:'2% milk half gallon'},
 moz:{n:'Mozzarella, part-skim, shredded',g:'Eggs & dairy',u:'g',p:24,k:300,w:[2.24,227,0,'8 oz'],t:[2.59,227,0,'8 oz'],q:'part skim shredded mozzarella 8 oz'},
 feta:{n:'Feta crumbles',g:'Eggs & dairy',u:'g',p:14,k:265,w:[2.48,113,0,'4 oz'],t:[2.79,113,0,'4 oz'],q:'feta crumbles 4 oz'},
 // Produce
 swp:{n:'Sweet potatoes',g:'Produce',u:'g',p:1.6,k:86,w:[3.47,1361,0,'3 lb bag'],t:[3.99,1361,0,'3 lb bag'],q:'sweet potatoes 3 lb bag'},
 broc:{n:'Broccoli crowns',g:'Produce',u:'g',p:2.8,k:34,w:[1.97,454,0,'per lb'],t:[2.29,454,0,'per lb'],q:'broccoli crowns'},
 bpep:{n:'Bell peppers',g:'Produce',u:'ea',p:1.7,k:37,w:[0.98,1,0,'each'],t:[1.19,1,0,'each'],q:'bell pepper'},
 spin:{n:'Baby spinach',g:'Produce',u:'g',p:2.9,k:23,w:[1.98,142,0,'5 oz'],t:[2.49,142,0,'5 oz'],q:'baby spinach 5 oz'},
 oni:{n:'Red onions',g:'Produce',u:'ea',p:1.6,k:60,w:[0.90,1,0,'each'],t:[1.00,1,0,'each'],q:'red onion'},
 lem:{n:'Lemons',g:'Produce',u:'ea',p:0.4,k:17,w:[3.92,7,1,'2 lb bag'],t:[0.89,1,0,'each'],q:'lemons'},
 gar:{n:'Garlic',g:'Produce',u:'clove',p:0,k:4,w:[0.72,10,1,'1 head'],t:[0.79,10,0,'1 head'],q:'garlic bulb'},
 tom:{n:'Roma tomatoes',g:'Produce',u:'ea',p:0.5,k:11,w:[0.75,1,0,'each'],t:[0.90,1,0,'each'],q:'roma tomatoes'},
 cuc:{n:'Cucumber',g:'Produce',u:'ea',p:2,k:45,w:[0.78,1,0,'each'],t:[0.89,1,0,'each'],q:'cucumber'},
 par:{n:'Parsley',g:'Produce',u:'bunch',p:0,k:0,w:[0.88,1,0,'bunch'],t:[1.29,1,0,'bunch'],q:'fresh parsley'},
 rom:{n:'Romaine lettuce',g:'Produce',u:'head',p:3,k:50,w:[1.98,1,0,'head'],t:[2.49,1,0,'head'],q:'romaine lettuce'},
 ban:{n:'Bananas',g:'Produce',u:'ea',p:1.3,k:105,w:[0.27,1,0,'each'],t:[0.29,1,0,'each'],q:'bananas'},
 app:{n:'Apples',g:'Produce',u:'ea',p:0.5,k:95,w:[4.47,6,0,'3 lb bag'],t:[4.99,6,0,'3 lb bag'],q:'gala apples 3 lb bag'},
 ber:{n:'Frozen mixed berries',g:'Produce',u:'g',p:0.8,k:50,w:[7.24,907,0,'2 lb bag'],t:[7.99,907,0,'2 lb bag'],q:'frozen mixed berries'},
 // Pantry
 oats:{n:'Old-fashioned oats',g:'Pantry',u:'g',p:13.2,k:379,w:[4.27,1190,0,'42 oz'],t:[4.49,1190,0,'42 oz'],q:'old fashioned oats 42 oz'},
 rice:{n:'Brown rice',g:'Pantry',u:'g',p:7.9,k:367,w:[1.98,907,0,'2 lb'],t:[2.49,907,0,'2 lb'],q:'long grain brown rice 2 lb'},
 chia:{n:'Chia seeds',g:'Pantry',u:'g',p:16.5,k:486,w:[3.98,340,0,'12 oz'],t:[4.99,340,0,'12 oz'],q:'chia seeds'},
 pb:{n:'Natural peanut butter (peanuts, salt)',g:'Pantry',u:'g',p:22.5,k:588,w:[2.48,454,0,'16 oz'],t:[2.99,454,0,'16 oz'],q:'natural creamy peanut butter'},
 bean:{n:'Black beans, canned',g:'Pantry',u:'g',p:7,k:91,w:[0.78,240,0,'15 oz can'],t:[0.89,240,0,'15 oz can'],q:'black beans 15 oz can'},
 chp:{n:'Chickpeas, canned',g:'Pantry',u:'g',p:7,k:139,w:[0.78,240,0,'15 oz can'],t:[0.89,240,0,'15 oz can'],q:'chickpeas 15 oz can'},
 dtom:{n:'Diced tomatoes, canned',g:'Pantry',u:'g',p:0.8,k:32,w:[0.92,411,0,'14.5 oz can'],t:[0.99,411,0,'14.5 oz can'],q:'diced tomatoes 14.5 oz can'},
 wwf:{n:'Whole wheat flour',g:'Pantry',u:'g',p:13.2,k:340,w:[3.98,2268,0,'5 lb'],t:[3.99,2268,0,'5 lb'],q:'whole wheat flour'},
 apf:{n:'All-purpose flour',g:'Pantry',u:'g',p:10.3,k:364,w:[2.98,2268,0,'5 lb'],t:[2.99,2268,0,'5 lb'],q:'all purpose flour'},
 yst:{n:'Active dry yeast',g:'Pantry',u:'packet',p:0,k:0,w:[1.68,3,0,'3-pack'],t:[1.99,3,0,'3-pack'],q:'active dry yeast'},
 hon:{n:'Honey',g:'Pantry',u:'g',p:0.3,k:304,w:[3.48,340,0,'12 oz'],t:[3.99,340,0,'12 oz'],q:'honey',have:1},
 oil:{n:'Olive oil',g:'Pantry',u:'g',p:0,k:884,w:[5.98,460,0,'17 oz'],t:[6.99,460,0,'17 oz'],q:'extra virgin olive oil',have:1},
 vin:{n:'White vinegar',g:'Pantry',u:'g',p:0,k:0,w:[1.98,950,0,'32 oz'],t:[1.69,950,0,'32 oz'],q:'distilled white vinegar',have:1},
 // Spices (the shawarma ones start as "have it" since the Recipe Book already bought them)
 salt:{n:'Salt',g:'Spices',u:'jar',p:0,k:0,w:[0.68,1,0,'jar'],t:[0.99,1,0,'jar'],q:'salt',have:1},
 pep:{n:'Black pepper',g:'Spices',u:'jar',p:0,k:0,w:[2.98,1,0,'jar'],t:[2.99,1,0,'jar'],q:'ground black pepper',have:1},
 cum:{n:'Cumin',g:'Spices',u:'jar',p:0,k:0,w:[2.48,1,0,'jar'],t:[2.29,1,0,'jar'],q:'ground cumin',have:1},
 pap:{n:'Smoked paprika',g:'Spices',u:'jar',p:0,k:0,w:[2.08,1,1,'2 oz'],t:[2.29,1,0,'jar'],q:'smoked paprika',have:1},
 spc:{n:'Shawarma spices (coriander, turmeric, allspice, cardamom, sumac)',g:'Spices',u:'set',p:0,k:0,w:[21.39,1,0,'5 jars'],t:[18.45,1,0,'5 jars'],q:'ground coriander',have:1},
 cin:{n:'Cinnamon',g:'Spices',u:'jar',p:0,k:0,w:[1.38,1,0,'jar'],t:[2.29,1,0,'jar'],q:'ground cinnamon',have:1},
 gpw:{n:'Garlic powder',g:'Spices',u:'jar',p:0,k:0,w:[1.24,1,0,'jar'],t:[1.99,1,0,'jar'],q:'garlic powder'},
 chi:{n:'Chili powder',g:'Spices',u:'jar',p:0,k:0,w:[1.24,1,0,'jar'],t:[1.99,1,0,'jar'],q:'chili powder'},
 ore:{n:'Dried oregano',g:'Spices',u:'jar',p:0,k:0,w:[1.24,1,0,'jar'],t:[1.99,1,0,'jar'],q:'dried oregano'}
};
// Spice jars last for months: the shopping list counts them once, not per use.
const ONCE=new Set(['salt','pep','cum','pap','spc','cin','gpw','chi','ore']);

// RECIPES. slot: which meals it can fill. yield: servings per batch.
// prep: 'batch' = cooked on prep day; 'daily' = 2-minute assemble the day you eat it.
// use: [item, amount in the item's unit, how it reads in the recipe]
const RECIPES=[
{id:'eggbake',name:'Spinach feta egg bake',short:'Egg bake',slots:['b'],yield:4,prep:'batch',crispi:'Bake 325°F, 6-qt glass',mins:40,color:'#e3b448',
 use:[['egg',12,'12 large eggs'],['cot',226,'1 cup cottage cheese'],['spin',85,'3 packed cups baby spinach'],['bpep',1,'1 bell pepper, diced'],['oni',0.5,'½ red onion, diced'],['feta',57,'½ cup feta'],['oats',160,'2 cups oats, for the side'],['milk',480,'2 cups milk, for the side'],['oil',5,'1 tsp olive oil'],['gpw',0,'½ tsp garlic powder'],['salt',0,'½ tsp salt'],['pep',0,'¼ tsp pepper']],
 steps:[['Mix','Whisk eggs and cottage cheese until mostly smooth. Stir in spinach, pepper, onion, feta, garlic powder, salt and pepper.',0],['Bake','Brush the 6-qt glass with oil, pour it in. Bake 325°F for 25–30 minutes, until the center is set and doesn\'t jiggle.',28],['Cool and cut','Cool 10 minutes, cut into 4 squares, store in containers.',10],['Side oats','Each morning: ½ cup oats + ½ cup milk, microwave 2 minutes (or soak overnight).',0]],
 tips:['Reheat a square 45 seconds in the microwave, or Recrisp in the Crispi 3–4 minutes.','Keeps 4 days in the fridge.']},
{id:'oats',name:'Overnight protein oats',short:'Protein oats',slots:['b'],yield:1,prep:'daily',crispi:'No cooking',mins:5,color:'#c9a27a',
 use:[['oats',40,'½ cup oats'],['yogn',170,'¾ cup nonfat Greek yogurt'],['milk',120,'½ cup milk'],['chia',12,'1 tbsp chia seeds'],['ber',75,'½ cup frozen berries'],['pb',16,'1 tbsp peanut butter'],['hon',7,'1 tsp honey'],['cin',0,'pinch cinnamon']],
 steps:[['Jar it','Stir everything except berries in a jar. Berries on top.',0],['Fridge overnight','Eat cold in the morning. Make 2–3 jars at once if you want.',0]],
 tips:['Good on early work days: grab and go.']},
{id:'bowl',name:'Chicken, sweet potato & broccoli bowls',short:'Chicken bowl',slots:['l','d'],yield:4,prep:'batch',crispi:'Roast 400°F, both glasses',mins:50,color:'#d9763f',
 use:[['chkb',680,'1½ lb chicken breast'],['swp',907,'2 lb sweet potatoes, cubed'],['broc',454,'1 lb broccoli florets'],['rice',185,'1 cup brown rice (dry)'],['oil',34,'2½ tbsp olive oil'],['pap',0,'2 tsp smoked paprika'],['gpw',0,'1 tsp garlic powder'],['cum',0,'1 tsp cumin'],['salt',0,'salt and pepper']],
 steps:[['Rice','Cook 1 cup brown rice on the stove (about 45 min) while the rest cooks.',45],['Season','Toss chicken with 1 tbsp oil, paprika, garlic powder, cumin, salt. Toss sweet potato cubes with 1 tbsp oil and salt (the last ½ tbsp goes on the broccoli).',0],['Sweet potatoes','6-qt glass, Roast 400°F 20 minutes, shake halfway.',20],['Chicken','Chicken in the 2.5-qt glass (or after the potatoes), Air Fry 380°F 10 minutes, flip, 6–8 more to 165°F.',17],['Broccoli','Broccoli with ½ tbsp oil and salt, Air Fry 375°F 6–8 minutes until the edges char.',7],['Pack','Slice chicken. Split rice, sweet potato, broccoli and chicken into 4 containers.',0]],
 tips:['Pound or butterfly thick breasts so they cook evenly.','Reheat 2 minutes in the microwave; the broccoli is best Recrisped 3 minutes.']},
{id:'shawarma',name:'Chicken shawarma wraps',short:'Shawarma wrap',slots:['l','d'],yield:6,prep:'batch',crispi:'Air fry 400°F + bake flatbread',mins:75,color:'#b85c2c',book:'../#shawarma',
 use:[['chkt',907,'2 lb chicken thighs'],['yogw',340,'1½ cups whole-milk Greek yogurt'],['lem',2,'2 lemons'],['gar',7,'7 garlic cloves'],['oil',68,'5 tbsp olive oil'],['vin',15,'1 tbsp white vinegar'],['wwf',120,'1 cup whole wheat flour'],['apf',125,'1 cup all-purpose flour'],['yst',0.45,'1 tsp yeast'],['hon',7,'1 tsp honey'],['oni',1,'1 red onion'],['tom',2,'2 tomatoes'],['cuc',1,'1 cucumber'],['par',0.5,'parsley'],['rom',0.5,'½ head romaine'],['cum',0,'spices: see Recipe Book'],['pap',0,''],['spc',0,''],['cin',0,''],['salt',0,''],['pep',0,'']],
 steps:[['Follow the Recipe Book','The full recipe with timers is in the Recipe Book app. One wrap is one serving.',0]],
 tips:['Flatbreads freeze well: wrap each one, thaw on Recrisp.']},
{id:'salmon',name:'Lemon garlic salmon, rice & broccoli',short:'Salmon plate',slots:['d','l'],yield:4,prep:'batch',crispi:'Air fry 390°F, 6-qt glass',mins:45,color:'#e08a6d',
 use:[['sal',680,'1½ lb salmon (4 fillets)'],['rice',185,'1 cup brown rice (dry)'],['broc',454,'1 lb broccoli florets'],['oil',27,'2 tbsp olive oil'],['lem',1,'1 lemon'],['gar',3,'3 garlic cloves'],['hon',7,'1 tsp honey'],['pap',0,'1 tsp paprika'],['salt',0,'salt and pepper']],
 steps:[['Thaw','Move frozen fillets to the fridge the night before (or 20 min in cold water, still sealed).',0],['Rice','Cook 1 cup brown rice (about 45 min).',45],['Glaze','Mix 1 tbsp oil, lemon juice, grated garlic, honey, paprika, salt. Brush on the fillets.',0],['Salmon','Fillets skin-down in the 6-qt glass, Air Fry 390°F 8–10 minutes, to 145°F.',9],['Broccoli','Broccoli with 1 tbsp oil and salt, Air Fry 375°F 6–8 minutes.',7],['Pack','Rice, broccoli and one fillet per container.',0]],
 tips:['Salmon is best eaten within 3 days, so this goes in the second prep.','Reheat gently: 60–90 seconds at half power.']},
{id:'peppers',name:'Turkey stuffed peppers',short:'Stuffed peppers',slots:['d','l'],yield:4,prep:'batch',crispi:'Bake 375°F, 6-qt glass',mins:50,color:'#c2453a',
 use:[['tky',680,'1½ lb ground turkey 93%'],['bpep',4,'4 bell peppers, halved'],['bean',240,'1 can black beans, rinsed'],['rice',95,'½ cup brown rice (dry)'],['dtom',411,'1 can diced tomatoes'],['oni',1,'1 red onion, diced'],['gar',3,'3 garlic cloves'],['moz',113,'1 cup shredded mozzarella'],['oil',14,'1 tbsp olive oil'],['chi',0,'1 tbsp chili powder'],['cum',0,'2 tsp cumin'],['ore',0,'1 tsp oregano'],['salt',0,'salt']],
 steps:[['Rice','Cook ½ cup brown rice.',45],['Filling','Brown turkey with onion and garlic in a pan, 8–10 min. Stir in beans, tomatoes, rice, chili powder, cumin, oregano, salt.',9],['Stuff','Halve and seed the peppers, fill each half, set in the 6-qt glass (two rounds if needed).',0],['Bake','Bake 375°F 15 minutes, add cheese, 3–5 more until melted.',18],['Pack','Two halves per container.',0]],
 tips:['Keeps 4 days. Reheat 2 minutes covered.']},
{id:'yogbowl',name:'Greek yogurt bowl',short:'Yogurt bowl',slots:['s'],yield:1,prep:'daily',crispi:'No cooking',mins:2,color:'#a7b8d6',
 use:[['yogn',227,'1 cup nonfat Greek yogurt'],['ber',75,'½ cup berries'],['pb',16,'1 tbsp peanut butter'],['hon',7,'1 tsp honey']],
 steps:[['Assemble','Yogurt, berries, peanut butter, honey. Frozen berries thaw in about 10 minutes.',0]],tips:[]},
{id:'cottage',name:'Cottage cheese & apple',short:'Cottage cheese',slots:['s'],yield:1,prep:'daily',crispi:'No cooking',mins:2,color:'#d9cfa6',
 use:[['cot',226,'1 cup cottage cheese'],['app',1,'1 apple, sliced'],['cin',0,'cinnamon']],
 steps:[['Assemble','Cottage cheese, sliced apple, pinch of cinnamon.',0]],tips:[]},
{id:'eggsnack',name:'Crispi hard-boiled eggs & banana',short:'Eggs + banana',slots:['s'],yield:1,prep:'daily',crispi:'Air fry 270°F',mins:2,color:'#f0d78c',
 use:[['egg',3,'3 eggs'],['ban',1,'1 banana'],['salt',0,'salt and pepper']],
 steps:[['Batch the eggs on prep day','Eggs straight into the 6-qt glass, Air Fry 270°F 15 minutes, then into ice water 5 minutes. Peel and keep in the fridge up to a week.',15],['Snack','3 eggs and a banana.',0]],tips:[]},
{id:'pbban',name:'Banana, peanut butter & milk',short:'PB banana + milk',slots:['s'],yield:1,prep:'daily',crispi:'No cooking',mins:2,color:'#b9874b',
 use:[['ban',1,'1 banana'],['pb',24,'1½ tbsp peanut butter'],['milk',240,'1 cup milk']],
 steps:[['Assemble','Slice the banana, dip in peanut butter, glass of milk.',0]],tips:['A calorie top-up for heavy training days.']},
{id:'chick',name:'Crispy chickpeas',short:'Crispy chickpeas',slots:['s'],yield:4,prep:'batch',crispi:'Air fry 390°F',mins:20,color:'#d6a05a',
 use:[['chp',480,'2 cans chickpeas'],['oil',14,'1 tbsp olive oil'],['pap',0,'1 tsp smoked paprika'],['cum',0,'½ tsp cumin'],['salt',0,'salt']],
 steps:[['Dry','Rinse and pat very dry. Let air-dry 10 minutes.',10],['Air fry','Air Fry 390°F 15–18 minutes, shake every 5, until crunchy. Toss with oil and spices for the last 2 minutes.',16]],
 tips:['Store in a jar with the lid cracked so they stay crunchy.']}
];
const SLOTS=[['b','Breakfast'],['l','Lunch'],['s','Snack'],['d','Dinner'],['e','Evening snack']];
// Default week. Index 0 = Sunday. Sunday prep covers Sun–Wed, Wednesday prep covers Thu–Sat.
const PREPS=[{day:0,name:'Sunday prep',covers:[0,1,2,3]},{day:3,name:'Wednesday prep',covers:[4,5,6]}];
const PLAN=[
 {b:'eggbake',l:'bowl',s:'pbban',d:'peppers',e:'chick'},
 {b:'eggbake',l:'bowl',s:'pbban',d:'peppers',e:'chick'},
 {b:'eggbake',l:'bowl',s:'pbban',d:'peppers',e:'chick'},
 {b:'eggbake',l:'bowl',s:'pbban',d:'peppers',e:'chick'},
 {b:'oats',l:'shawarma',s:'eggsnack',d:'salmon',e:'pbban'},
 {b:'oats',l:'shawarma',s:'eggsnack',d:'salmon',e:'pbban'},
 {b:'oats',l:'shawarma',s:'yogbowl',d:'salmon',e:'pbban'}
];
if(typeof module!=='undefined')module.exports={ITEMS,RECIPES,PLAN,PREPS,SLOTS,ONCE};
