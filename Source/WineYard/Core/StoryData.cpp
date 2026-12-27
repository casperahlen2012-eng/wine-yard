// All story texts and numbers. In the texts {domein}, {jaar} and {werker} are filled in by Story::fill.
// Ids are written into saved games: add new ones freely, but never rename or reuse an old one.
#include "Story.h"

namespace wy
{
// Short names for the tables. In their own namespace, because Unreal may compile several files as one.
namespace storydata
{
using P = Person;
using M = Metric;
static constexpr int V(Variety v) { return (int)v; }
static constexpr int B(Building b) { return (int)b; }
static constexpr int U(Upgrade u) { return (int)u; }
static constexpr int Who(Person p) { return (int)p; }
static constexpr int Spring = 1, Summer = 2, Autumn = 4, Winter = 8, Growing = 7, Always = 15, Once = 100000;

static const PersonInfo& person(Person p)
{
	static const PersonInfo people[] = {
		{"Oma Marguerite", "Je grootmoeder", "Maakte een halve eeuw wijn in dit huis. Ze liet je alles na, ook haar brieven."},
		{"Bernard Lacroix", "De buurman", "Trots, koppig en de beste wijnmaker van het dal. Hij en oma spraken al jaren niet meer met elkaar."},
		{"Madame Fournier", "Oma's oude keldermeester", "Hélène werkte dertig jaar naast oma. Ze ziet alles en zegt het ook."},
		{"Théo Garrigue", "Monteur", "Krijgt elke motor weer aan de praat, meestal met onderdelen van een andere motor."},
		{"Colette Aubry", "Bistro Chez Colette", "Haar bistro is het hart van het dorp. Als Colette je wijn schenkt, weet iedereen het."},
		{"Josiane Perrot", "Burgemeester van Valmoret", "Wil het dorp weer op de kaart zetten en kan daar goede wijn bij gebruiken."},
		{"Maître Delmas", "Notaris", "Bewaart oma's papieren en houdt van nette mappen."},
		{"Lucie Bonnard", "Imker", "Haar bijen vliegen door het hele dal. Ze weet eerder dan de weerman wat het weer doet."},
		{"Het dorp", "Valmoret", "Driehonderd inwoners, één bakker en heel veel meningen."},
	};
	return people[(int)p];
}

static const std::vector<ChapterInfo>& chapters()
{
	static const std::vector<ChapterInfo> all = {
		{"De erfenis", "Een leeg huis, tweehonderd euro en een stapel brieven."},
		{"Het dorp", "Valmoret kijkt of het licht in oma's huis blijft branden."},
		{"Naam maken", "De wijn krijgt een naam, en iemand herkent de smaak."},
		{"Grand domaine", "Wat oma begon, maak jij af."},
	};
	return all;
}

// ---------------------------------------------------------------- quests

static const std::vector<QuestInfo>& quests()
{
	static const std::vector<QuestInfo> all = {
		// Chapter 1: the tutorial. Every step teaches one thing.
		{"onkruid", 0, nullptr, P::Mamie, "Lieve schat",
			"Als je dit leest, is het huis van jou. Schrik niet van de tuin, ik kon er de laatste jaren niet meer tegenop. Naast het huis liggen nog veldjes met mijn oude stokken. Ze zijn taai, net als ik. Klik op zo'n veldje en haal het onkruid weg, dan zie je wat er nog leeft. Doe je laarzen aan. Die staan nog bij de deur, met een egel erin.",
			"Daar staan ze. Zesenveertig jaar oud, en ze leven nog! De egel ook.",
			{{"Wied een veldje met oude stokken", {M::WeededPlots, 0, 1}, Focus::Plot}}, 60, 0, 30, nullptr},
		{"flessen", 0, "onkruid", P::Mamie, "De flessen achter de trap",
			"Ik heb je weinig geld nagelaten, dat weet ik. Maar achter de keldertrap liggen nog flessen die opa voor een goede dag bewaarde. Die dag is nu. Verkoop er zes op de markt. Drink er ook een op ons.",
			"De eerste munten in de spaarpot. Zo begonnen wij ook.",
			{{"Verkoop flessen op de markt", {M::BottlesSold, 0, 6}, Focus::Market}}, 40, 0, 40, "bernard_kennismaking"},
		{"grond", 0, "flessen", P::Mamie, "Nieuwe grond",
			"Van een paar oude stokken kun je niet leven. Klik op een verwilderd veld, ruim de struiken en ploeg het om. Kijk eerst naar de grond: elke druif heeft een soort waar hij van houdt. Mijn gereedschap is versleten, dus neem de tijd.",
			"Omgeploegde aarde na de regen. Er is geen lekkerder geur.",
			{{"Ruim en ploeg een veld", {M::OpenedPlots, 0, 1}, Focus::Plot}}, 50, 0, 50, nullptr},
		{"rij", 0, "grond", P::Mamie, "Je eerste rij",
			"Nu komt het leukste. Klik op je geploegde veld en kies wat je wilt planten. Zaadjes zijn goedkoop, maar vragen jaren geduld. Een stek kost meer en geeft eerder druiven. Merlot vergeeft je fouten. Pinot Noir vergeeft je niets.",
			"Een wijnstok plant je voor later. Goed dat je begonnen bent.",
			{{"Plant een nieuw veld", {M::NewVines, 0, 1}, Focus::Shop}}, 80, 0, 70, nullptr},
		{"zorg", 0, "rij", P::Mamie, "Goed verzorgen",
			"Loop elke ochtend even langs de rijen. Droge grond, onkruid en zieke bladeren zie je het beste met je koffie nog in je hand. Zorg dat drie veldjes er gezond bij staan.",
			"Kijk nou. Ze knappen op omdat er weer iemand naar ze omkijkt.",
			{{"Houd drie beplante velden gezond", {M::HealthyPlots, 0, 3}, Focus::Plot}}, 80, 0, 70, nullptr},
		{"oogst", 0, "rij", P::Mamie, "De eerste oogst",
			"Nu moet je wachten, en dat is het moeilijkste van alles. Druiven hebben de hele zomer nodig. Pas in september zijn de eerste zoet genoeg, en de laatste soorten in oktober. Te vroeg en je wijn is zuur, te laat en je maakt jam. Zie je dat ze rijp zijn? Klik dan op het veld en pluk ze. Proef er gerust een paar. Ik proefde er altijd te veel.",
			"Paarse handen. Dat gaat er de eerste week niet af.",
			{{"Oogst rijpe druiven", {M::Harvests, 0, 1}, Focus::Plot}}, 120, 0, 120, nullptr},
		{"pers", 0, "oogst", P::Mamie, "Door de voordeur",
			"Klik op het huis, dan ga je naar binnen. Daar is onze wijnmakerij, met de mandpers van opa in het midden. Hij piept, maar hij doet het. Laat de druiven niet liggen: na twee dagen worden ze minder. Na het persen gist het sap een dag of vijf. Dan ruikt het hele huis ernaar.",
			"Hoor je het borrelen? Dat geluid heb ik gemist.",
			{{"Pers je druiven", {M::Pressed, 0, 1}, Focus::Cellar}}, 100, 0, 80, nullptr},
		{"fles", 0, "pers", P::Mamie, "Je eigen fles",
			"Kijk af en toe binnen bij de kuip. Is het gisten klaar, dan kun je bottelen. Ongeduld mag, bij de eerste fles. Schrijf het jaar op het etiket, en zet er gerust de naam van het huis bij. Dat deed ik ook, en de buurman was woest.",
			"Een fles met jouw jaar erop. Zet er één apart. Dat is geen advies maar een opdracht.",
			{{"Bottel je eerste wijn", {M::Bottled, 0, 1}, Focus::Cellar}}, 150, 1, 120, nullptr},

		// Chapter 2: the village.
		{"bestelling", 1, "flessen", P::Colette, "Een tafel voor vier",
			"Welkom in Valmoret! Je oma leverde hier dertig jaar haar wijn en mijn vaste gasten vragen er nog steeds naar. Kijk eens bij de bestellingen. De restaurants in de streek betalen beter dan de markt, zolang je op tijd levert.",
			"Je hebt geleverd wat je beloofde. Dat gaat hier sneller rond dan het nieuws.",
			{{"Lever een bestelling", {M::ContractsDone, 0, 1}, Focus::Orders}}, 150, 1, 120, nullptr},
		{"gereedschap", 1, "fles", P::Theo, "Zonde van je rug",
			"Ik zag je bezig met die schoffel van je oma. Die steel is ouder dan ik. Koop goed handgereedschap, dan gaat al het werk op het land sneller. Je rug zal je bedanken.",
			"Kijk, dat is een schoffel. Die andere hang je maar boven de open haard.",
			{{"Koop beter gereedschap", {M::Level, U(Upgrade::Tools), 1}, Focus::Shop}}, 150, 0, 80, nullptr},
		{"hulp", 1, "fles", P::Fournier, "Je kunt niet alles zelf",
			"Je oma dacht ook dat ze alles alleen kon. Tot de oogst van dat ene natte jaar. Neem iemand in dienst. Let op waar iemand goed in is, want een snoeier is nog geen plukker.",
			"Twee paar handen. En iemand om tegen te mopperen, dat scheelt ook.",
			{{"Neem iemand in dienst", {M::Workers, 0, 1}, Focus::People}}, 200, 0, 100, nullptr},
		{"snoei", 1, "oogst", P::Mamie, "Winterwerk",
			"Van december tot februari slapen de stokken, en juist dan maak je het volgende jaar. Trek je dikste trui aan en snoei ze. Wie in januari binnen blijft zitten, proeft dat in september.",
			"Kale stokken in de sneeuw, netjes op een rij. Zo hoort het.",
			{{"Snoei drie velden in de winter", {M::WinterPruned, 0, 3}, Focus::Plot}}, 120, 0, 100, nullptr},
		{"dak", 1, "bestelling", P::Mamie, "Een dak boven je hoofd",
			"Het lekt boven de slaapkamer. Ik zette er een pan onder en noemde het een oplossing. Doe jij het beter. Een huis dat er verzorgd uitziet, verkoopt ook wijn.",
			"Nieuwe luiken! Het huis kijkt weer het dal in.",
			{{"Knap het wijnhuis op", {M::Level, U(Upgrade::House), 1}, Focus::House}}, 400, 2, 200, "lacroix_bod"},
		{"tractor", 1, "gereedschap", P::Theo, "Zij heet Babette",
			"In je schuur staat een tractor onder een zeil. Je oma noemde haar Babette. De motor zit vast, de banden zijn lek en er woont een muis in het luchtfilter. Geef me een week en wat geld, dan rijdt ze weer.",
			"Ze startte bij de derde poging. De muis is verhuisd.",
			{{"Laat oma's tractor repareren", {M::Level, U(Upgrade::Tractor), 1}, Focus::Shop}}, 250, 0, 200, nullptr},
		{"buurland", 1, "dak", P::Delmas, "Een stuk grond te koop",
			"Geachte erfgenaam, naast uw domein komt een tile vrij. Uw grootmoeder heeft er altijd een oogje op gehad, zo blijkt uit haar dossier. Ik houd de akte graag voor u klaar.",
			"Getekend en gestempeld. Uw grootmoeder zou de champagne hebben opengetrokken, en geen van ons beiden zou er iets van hebben gezegd.",
			{{"Breid het domein uit met een tile", {M::Tiles, 0, 5}, Focus::Land}}, 500, 0, 200, nullptr},
		{"soorten", 1, "dak", P::Fournier, "Niet alles op één kaart",
			"Eén druif is één risico. Komt er vorst, dan ben je alles kwijt. Plant drie rassen en geef elk ras de grond die erbij past. Dat is geen luxe maar gezond verstand.",
			"Drie rassen, drie karakters. Net een familie.",
			{{"Laat drie rassen groeien", {M::Varieties, 0, 3}, Focus::Shop}}, 250, 0, 150, nullptr},
		{"vat", 1, "soorten", P::Fournier, "Geduld in eikenhout",
			"Achter in de schuur liggen nog twee vaten. Leg er wijn in en vergeet dat ze er liggen. Cabernet, Syrah en die rare druif van je oma worden er het mooist van. Sauvignon Blanc niet, die wil jong gedronken worden.",
			"Nu begint het moeilijkste van het vak: ervan afblijven.",
			{{"Laat honderd liter rijpen op vat", {M::BarrelLitres, 0, 100}, Focus::Cellar}}, 300, 0, 180, nullptr},

		// Chapter 3: a name.
		{"wedstrijd", 2, "fles", P::Josiane, "Concours des Vins",
			"Elke winter kiest Valmoret de wijn van het jaar. Alle domeinen uit het dal doen mee en Bernard Lacroix wint bijna altijd. Dat begint het dorp een beetje te vervelen. Stuur je beste wijn in!",
			"Je doet mee. Heel het dorp heeft er al een mening over.",
			{{"Doe mee aan de wijnwedstrijd", {M::Entered, 0, 1}, Focus::Competition}}, 200, 1, 120, nullptr},
		{"kwaliteit", 2, "vat", P::Mamie, "Een wijn om stil van te worden",
			"Ik heb in mijn leven misschien vijf flessen gemaakt waar iedereen aan tafel stil van werd. Het geheim? Goede grond, gezonde stokken, op tijd snoeien, precies op tijd plukken. En een beetje geluk. Maar vertel dat laatste aan niemand.",
			"Ik hoor de stilte tot hier.",
			{{"Maak een wijn van 85 punten", {M::BestQuality, 0, 85}, Focus::Cellar}}, 800, 3, 350, nullptr},
		{"medaille", 2, "wedstrijd", P::Colette, "Ik hou een plekje vrij",
			"Boven de bar hangt een lijst met alle medailles van je oma. De laatste is van twaalf jaar geleden. Er is nog precies ruimte voor een nieuwe.",
			"Hij hangt. Mijn gasten proosten er al de hele avond op.",
			{{"Win een medaille", {M::Medals, 0, 1}, Focus::Competition}}, 1000, 2, 400, nullptr},
		{"vasteklanten", 2, "bestelling", P::Colette, "Vaste klanten",
			"Een klant wint je met een goede fles. Je houdt hem door elke keer weer te leveren. Zorg dat twee zaken vast bij je bestellen, dan slaap je een stuk rustiger.",
			"Vaste klanten bestellen vanzelf. Vergeet ze alleen nooit.",
			{{"Maak van twee zaken een vaste klant", {M::LoyalClients, 0, 2}, Focus::Orders}}, 500, 3, 300, nullptr},
		{"bedrijfsleider", 2, "hulp", P::Fournier, "Ik verveel me",
			"Sinds je oma er niet meer is, zit ik thuis naar mijn geraniums te kijken. Vreselijke planten. Neem me weer in dienst. Dan regel ik het dagelijkse werk en houd jij je bezig met de wijn.",
			"Mooi. De geraniums mag je hebben.",
			{{"Stel Madame Fournier aan als bedrijfsleider", {M::Level, U(Upgrade::Foreman), 1}, Focus::People}}, 400, 0, 250, nullptr},
		{"proeflokaal", 2, "buurland", P::Josiane, "Er komt een wijnroute",
			"De streek krijgt een wijnroute, en ik wil dat die door Valmoret loopt. Dan moet er wel een plek zijn waar mensen kunnen proeven. Een proeflokaal op jouw binnenplaats zou perfect zijn.",
			"Je staat op de kaart! Letterlijk, hij hangt al bij de bakker.",
			{{"Bouw een proeflokaal", {M::HasBuilding, B(Building::TastingRoom), 1}, Focus::Shop}}, 800, 3, 400, nullptr},
		{"gasten", 2, "proeflokaal", P::Josiane, "Volle terrassen",
			"De eerste gasten zijn enthousiast. Een van hen heeft in het dorp een huis gekocht, dus pas op wat je schenkt. Haal je de honderd bezoekers?",
			"Honderd gasten! De bakker heeft een tweede oven besteld.",
			{{"Ontvang honderd bezoekers", {M::Visitors, 0, 100}, Focus::House}}, 800, 3, 400, nullptr},
		{"mamieranken", 2, "kwaliteit", P::Fournier, "Oma's vergeten druif",
			"Die oude stokken van je oma staan in geen enkel boek. Ik heb het nagevraagd. Als er iets met die drie veldjes gebeurt, is het ras weg. Neem stekken en plant er meer. Zes velden, dan slaap ik weer.",
			"Zes velden. Nu kan één slechte winter ze niet meer uitwissen.",
			{{"Laat oma's ras op zes velden groeien", {M::MamiePlots, 0, 6}, Focus::Shop}}, 700, 2, 400, "lacroix_stekken"},

		// Chapter 4: grand domaine.
		{"grootland", 3, "proeflokaal", P::Delmas, "Het oude kadaster",
			"In mijn archief vond ik een kaart van honderd jaar oud. Het domein was toen negen tiles groot. Uw overgrootvader verloor de rest bij het kaarten. Ik dacht dat u dat wilde weten.",
			"De kaart klopt weer. Speelt u zelf kaart? Dat zou ik afraden.",
			{{"Breng het domein terug naar negen tiles", {M::Tiles, 0, 9}, Focus::Land}}, 1500, 3, 600, nullptr},
		{"goud", 3, "medaille", P::Bernard, "Eén keer, geen toeval",
			"Een medaille kan iedereen een keer winnen. Goud niet. Ik zeg het maar vast, zodat je niet teleurgesteld bent.",
			"Goud. Verdiend. En nu praten we er niet meer over.",
			{{"Win goud op de wijnwedstrijd", {M::Gold, 0, 1}, Focus::Competition}}, 2500, 4, 800, nullptr},
		{"schuldenvrij", 3, "bedrijfsleider", P::Delmas, "Een schone lei",
			"Uw grootmoeder had een hekel aan schulden. Ze schreef elke cent op in een blauw schrift. De laatste bladzijde is leeg. Ik zou het mooi vinden als u die invult: veertigduizend euro verdiend en geen lening meer.",
			"Ik heb het schrift afgesloten en er een lintje omheen gedaan. Dat mag een notaris best eens doen.",
			{{"Verdien veertigduizend euro", {M::Earned, 0, 40000}, Focus::Market}, {"Heb geen lening", {M::NoLoan, 0, 1}, Focus::Market}}, 2000, 2, 800, nullptr},
		{"binnenplaats", 3, "gasten", P::Fournier, "Een echte binnenplaats",
			"Toen ik hier begon, was het van 's ochtends vroeg tot 's avonds laat druk op de binnenplaats. Kuipers, plukkers, kippen. Maak er weer een bedrijf van waar je tegen iemand op botst.",
			"Vanochtend botste ik tegen drie mensen op. Heerlijk.",
			{{"Laat zeven gebouwen op het domein staan", {M::Buildings, 0, 7}, Focus::Shop}}, 2000, 2, 700, nullptr},
		{"granddomaine", 3, "dak", P::Mamie, "Zoals het was",
			"Op de foto in de gang zie je het huis zoals het was toen ik er als bruid binnenkwam. Klimrozen, blauwe luiken, een lange tafel buiten. Ik heb het nooit meer zo gekregen. Misschien lukt het jou.",
			"Zet de lange tafel buiten. Ik neem de stoel aan het hoofd, al zie je me niet.",
			{{"Maak van het huis een grand domaine", {M::Level, U(Upgrade::House), 3}, Focus::House}}, 5000, 5, 1200, nullptr},
		{"cuvee", 3, "granddomaine", P::Mamie, "Cuvée Marguerite",
			"Dit is de laatste brief. Ik heb altijd één wijn willen maken die alleen uit onze eigen druif komt en die niemand meer vergeet. Het is me nooit gelukt. Ik had er de grond niet voor, of de tijd, of de buurman. Jij hebt ze alle drie. Maak hem voor me.",
			"Ze zeggen dat je een wijn moet laten ademen. Vandaag adem ik mee.",
			{{"Bottel een nieuwe Vigne de Mamie van 90 punten", {M::MamieQuality, 0, 90}, Focus::Cellar}, {"Laat oma's ras op zes velden groeien", {M::MamiePlots, 0, 6}, Focus::Shop}}, 5000, 10, 2000, "cuvee_feest"},
	};
	return all;
}

// ---------------------------------------------------------------- letters that arrive by themselves

static const std::vector<LetterInfo>& letters()
{
	static const std::vector<LetterInfo> all = {
		// Grandmother's diary. Together the pages tell why she and the neighbour stopped talking.
		{"dagboek1", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 1",
			"De winter van de grote vorst. Min tweeëntwintig vannacht. Je hoorde de stokken barsten, alsof iemand in het donker op noten stapte. Henri Lacroix en ik liepen met een lantaarn langs de rijen. Alles dood. Hij zei niets en ik ook niet.", {M::Harvests, 0, 1}},
		{"dagboek2", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 2",
			"April. Eén stok loopt uit! Precies op de grens, half tegen onze muur en half tegen die van Lacroix. Niemand weet hoe hij daar komt. Henri heeft er zijn jas omheen gehangen tegen de nachtvorst. Hij liep zelf in zijn hemd naar huis.", {M::ContractsDone, 0, 1}},
		{"dagboek3", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 3",
			"Ik heb stekken genomen van onze wonderstok. Drie veldjes vol, naast de oprit. Henri zou de helft krijgen zodra ze sterk genoeg waren. Dat hebben we elkaar beloofd, met een glas erop. Hij noemt de druif 'die van ons'.", {M::Level, U(Upgrade::House), 1}},
		{"dagboek4", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 4",
			"Ruzie. In het dorp vertellen ze dat Henri de druif onder zijn eigen naam wil laten inschrijven. Ik ben naar hem toe gegaan en heb dingen gezegd die je niet terug kunt nemen. Hij keek me alleen maar aan. Zijn zoontje Bernard stond in de deur.", {M::Tiles, 0, 5}},
		{"dagboek5", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 5",
			"De oude stok aan de muur is vannacht omgezaagd. Ik weet niet door wie. Henri denkt door mij. Ik dacht door hem. Nu staan alleen mijn drie veldjes er nog, en ik geef hem niets.", {M::BestQuality, 0, 80}},
		{"dagboek6", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 6",
			"Henri is gestorven. Ik stond achter in de kerk. Bij het opruimen vond de notaris zijn aanvraag voor het register. Er stond niet 'Lacroix' op. Er stond 'Vigne de Marguerite'. Hij wilde hem naar mij noemen.", {M::Medals, 0, 1}},
		{"dagboek7", MailKind::Diary, P::Mamie, "Dagboek, bladzijde 7",
			"Vandaag stond Bernard bij het hek. Een man al, met de handen van zijn vader. Ik wilde het hem vertellen. In plaats daarvan zei ik iets over zijn hond. Wat ben ik toch een koppig mens.", {M::Friendship, Who(P::Bernard), 55}},
		{"dagboek8", MailKind::Diary, P::Mamie, "Dagboek, laatste bladzijde",
			"De helft was altijd voor hen. Dat staat zo in de belofte en zo zou het in mijn testament moeten staan, maar ik durf het Delmas niet te vragen. Als iemand dit ooit leest: je mag het goedmaken. Het hoeft niet. Maar het mag.", {M::MamiePlots, 0, 5}},

		// Tips: each arrives once, the first time that it is useful.
		{"tip_water", MailKind::Tip, P::Mamie, "Raad van oma: water", "De grond in een van je velden is kurkdroog. Een stok kan er even tegen, maar na een paar dagen gaat de gezondheid achteruit. Klik op het veld en kies Water geven. Later kun je een watertoren bouwen en druppelslangen aanleggen.", {M::DryPlots, 0, 1}},
		{"tip_ziekte", MailKind::Tip, P::Fournier, "Raad van Fournier: meeldauw", "Witte vlekken op het blad, dat is meeldauw. Het komt met de regen en springt over naar de velden ernaast. Spuit het zieke veld meteen. Rassen met een lage weerstand, zoals Pinot Noir, krijgen het als eerste.", {M::SickPlots, 0, 1}},
		{"tip_onkruid", MailKind::Tip, P::Mamie, "Raad van oma: onkruid", "Onkruid drinkt mee met je stokken en kost je druiven. In de lente groeit het het hardst. Schapen helpen trouwens ook, en ze klagen nooit over hun loon.", {M::WeedyPlots, 0, 5}},
		{"tip_vorst", MailKind::Tip, P::Lucie, "Raad van Lucie: vorst op komst", "Mijn bijen blijven binnen, dus het gaat vriezen. Vorst in het voorjaar kost je een deel van de knoppen. Tegen één nacht doe je weinig, maar vorstkaarsen en netten verdienen zich snel terug.", {M::FrostTomorrow, 0, 1}},
		{"tip_hitte", MailKind::Tip, P::Lucie, "Raad van Lucie: hitte op komst", "Morgen wordt het bloedheet. De druiven rijpen er sneller van, maar de grond droogt uit. Geef vandaag water, dan ben je de hitte voor.", {M::HeatTomorrow, 0, 1}},
		{"tip_rijp", MailKind::Tip, P::Mamie, "Raad van oma: rijpe druiven", "Een van je velden is rijp. Je hebt een paar dagen om op het beste moment te plukken. Daarna gaat de kwaliteit omlaag, en als de winter begint is alles verloren.", {M::RipePlots, 0, 1}},
		{"tip_druiven", MailKind::Tip, P::Fournier, "Raad van Fournier: niet laten liggen", "Er liggen druiven bij de pers die ouder zijn dan twee dagen. Ze verliezen nu elke dag punten. Pers ze, of verkoop ze zoals ze zijn.", {M::OldGrapes, 0, 1}},
		{"tip_wijn", MailKind::Tip, P::Fournier, "Raad van Fournier: bottelen of rijpen", "Je wijn is klaar met gisten. Heb je geld nodig, bottel hem dan nu. Kun je wachten, leg hem op vat. Vooral rode wijn wordt daar beter van en brengt dan veel meer op.", {M::WineReady, 0, 1}},
		{"tip_tanks", MailKind::Tip, P::Fournier, "Raad van Fournier: volle tanks", "Je tanks zitten bijna vol. Als er geen ruimte is, kun je niet persen, en dan bederven je druiven. Zorg vóór september voor ruimte: bottel wijn, leg wijn op vat of koop een extra kuip.", {M::TankShare, 0, 0.9f}},
		{"tip_snoei", MailKind::Tip, P::Mamie, "Raad van oma: snoeien", "De stokken slapen en zijn nog niet gesnoeid. Je hebt tot begin maart. Een gesnoeid veld geeft volgend jaar duidelijk betere druiven.", {M::UnprunedInWinter, 0, 1}},
		{"tip_mest", MailKind::Tip, P::Mamie, "Raad van oma: moe land", "Druiven nemen elk jaar iets mee uit de grond. Een van je velden is uitgeput. Geef mest, dan krijg je meer druiven en betere.", {M::PoorPlots, 0, 1}},
		{"tip_geld", MailKind::Tip, P::Delmas, "Raad van Delmas: krap bij kas", "U heeft bijna geen geld meer. U kunt druiven of flessen verkopen, of bij de bank een kleine lening nemen. Een lening is geen schande, zolang u er stokken van koopt en geen feest.", {M::MoneyBelow, 0, 15}},
		{"tip_lening", MailKind::Tip, P::Delmas, "Raad van Delmas: uw lening", "U gebruikt het grootste deel van wat de bank u wil lenen. U betaalt elke dag rente. Los in de herfst af, als de wijn verkocht is.", {M::LoanShare, 0, 0.8f}},
		{"tip_markt", MailKind::Tip, P::Colette, "Raad van Colette: spreid je verkoop", "Lieverd, als je iedereen tegelijk dezelfde wijn verkoopt, zakt de prijs. Verkoop in stukken en geef de markt een week rust. Restaurants betalen intussen gewoon de afgesproken prijs.", {M::BottlesSold, 0, 150}},
		{"tip_wedstrijd", MailKind::Tip, P::Josiane, "De inschrijving is open", "De inschrijving voor het Concours des Vins is open tot de jury proeft, halverwege de winter. Kies zelf welke wijn je instuurt. Doe je niets, dan neem ik je beste fles mee. Je hebt er drie flessen voor nodig.", {M::CompetitionDay, 0, 1}},

		// Lucie's almanac: what the real calendar asks for, once for every month.
		{"almanak3", MailKind::Tip, P::Lucie, "Lucie's almanak: maart", "De knoppen zwellen en mijn bijen doen hun eerste rondje, een beetje slordig nog. Dit is de maand om te ruimen, te ploegen en te planten.", {M::Month, 3, 1}},
		{"almanak4", MailKind::Tip, P::Lucie, "Lucie's almanak: april", "Kleine groene blaadjes overal! Pas wel op voor nachtvorst. Eén koude nacht en je knoppen bibberen eraf. Het onkruid heeft nergens last van.", {M::Month, 4, 1}},
		{"almanak5", MailKind::Tip, P::Lucie, "Lucie's almanak: mei", "Alles groeit nu zo hard dat je het bijna hoort. Je kunt nog prima planten. Wied een beetje bij en trakteer jezelf op aardbeien.", {M::Month, 5, 1}},
		{"almanak6", MailKind::Tip, P::Lucie, "Lucie's almanak: juni", "De druiven bloeien. De bloemetjes zijn zo klein dat niemand ze ziet, behalve de bijen en ik. Na regen even kijken of er geen meeldauw op het blad zit.", {M::Month, 6, 1}},
		{"almanak7", MailKind::Tip, P::Lucie, "Lucie's almanak: juli", "Warm! De stokken hebben dorst en ik ook. Geef op tijd water, en vergeet het dorpsfeest niet.", {M::Month, 7, 1}},
		{"almanak8", MailKind::Tip, P::Lucie, "Lucie's almanak: augustus", "De groene druiven krijgen hun kleur, eerst eentje, dan opeens allemaal. Niet plukken! Ze zien er rijp uit, maar ze jokken.", {M::Month, 8, 1}},
		{"almanak9", MailKind::Tip, P::Lucie, "Lucie's almanak: september", "Oogstmaand! Pinot Noir, Sauvignon, Chardonnay en Merlot zijn nu op hun best. Klik op de rijpe velden en pluk ze. Dan snel het huis in, naar de pers.", {M::Month, 9, 1}},
		{"almanak10", MailKind::Tip, P::Lucie, "Lucie's almanak: oktober", "Syrah en Cabernet zijn als laatste aan de beurt. Alle blaadjes worden goud en rood. Laat niets hangen, want wat in de winter nog aan de stok zit, is verloren.", {M::Month, 10, 1}},
		{"almanak11", MailKind::Tip, P::Lucie, "Lucie's almanak: november", "Mist, warme sokken en een borrelende kuip. Een mooie maand om binnen te zijn. Bottel wijn of leg hem op vat.", {M::Month, 11, 1}},
		{"almanak12", MailKind::Tip, P::Lucie, "Lucie's almanak: december", "De stokken slapen en mijn bijen zitten in een warm bolletje bij elkaar. Nu mag je snoeien. Kies ook alvast je beste flessen voor de wedstrijd.", {M::Month, 12, 1}},
		{"almanak1", MailKind::Tip, P::Lucie, "Lucie's almanak: januari", "Sneeuw op de paaltjes en pootafdrukken van een vos. De jury van het Concours proeft deze maand. Ik duim voor je, met wanten aan.", {M::Month, 1, 1}},
		{"almanak2", MailKind::Tip, P::Lucie, "Lucie's almanak: februari", "Nog heel even stil. Laatste kans om te snoeien, want straks worden de stokken wakker. Ik zag vanochtend het eerste sneeuwklokje!", {M::Month, 2, 1}},

		// Post from the valley: the world notices what you do.
		{"post_welkom", MailKind::Post, P::Delmas, "Betreft: de nalatenschap", "Hierbij de sleutels van het huis, de schuur en de kelder. Het saldo van de rekening is tweehonderd euro. De tractor staat op de lijst als 'mogelijk rijdend'. De brieven van uw grootmoeder stuur ik u een voor een, precies zoals zij het heeft opgedragen.", {M::Day, 0, 1}},
		{"post_huur", MailKind::Post, P::Village, "Gezien in de dorpskrant", "LICHT IN HET OUDE WIJNHUIS. Na jaren stilte is er weer beweging op {domein}. 'Ik dacht eerst dat het inbrekers waren,' zegt de bakker, 'maar inbrekers wieden niet.'", {M::QuestsDone, 0, 4}},
		{"post_fournier", MailKind::Post, P::Fournier, "Ik kwam langs", "Je was op het land, dus ik heb even in de kelder gekeken. Je vaten liggen scheef en je thermometer is van 1974. Verder ziet het er niet slecht uit. Dat zeg ik niet vaak.", {M::Bottled, 0, 1}},
		{"post_jaar2", MailKind::Post, P::Colette, "Een jaar verder", "Een jaar geleden zette de hele bistro geld in op hoe lang je het zou volhouden. Ik had 'langer dan een jaar' en heb een ham gewonnen. Kom langs, ik snijd hem vanavond aan.", {M::Year, 0, 2}},
		{"post_babette", MailKind::Post, P::Theo, "Over Babette", "Ze lekt een beetje olie. Dat hoort zo. Als ze géén olie lekt, is de olie op.", {M::Level, U(Upgrade::Tractor), 1}},
		{"post_moderne_tractor", MailKind::Post, P::Theo, "Een nieuwe tractor, dus", "Airco. Een scherm. Een stoel met vering. Ik zeg niets. Maar zet Babette alsjeblieft niet buiten in de regen.", {M::Level, U(Upgrade::Tractor), 2}},
		{"post_schapen", MailKind::Post, P::Village, "Brief van de postbode", "Beste bewoner, een van uw schapen heeft de post van de heer Lacroix opgegeten. Hij zegt dat het de belastingbrief was en laat u hartelijk bedanken.", {M::HasBuilding, B(Building::Sheep), 1}},
		{"post_bijen", MailKind::Post, P::Lucie, "Ze zijn gewend", "De bijen doen het goed bij jou. Ze hebben de lavendel achter de schuur gevonden. Praat af en toe tegen ze. Niet omdat het helpt, maar omdat het gezellig is.", {M::HasBuilding, B(Building::Bees), 1}},
		{"post_storm", MailKind::Post, P::Bernard, "Na de storm", "Jouw emmer lag in mijn vijver. Ik heb hem over de muur gezet. Er zat een kikker in. Die is gebleven. Bij mij zijn ook druiven kapot, voor het geval je dacht dat het alleen jou overkwam.", {M::StormsSeen, 0, 1}},
		{"post_reputatie", MailKind::Post, P::Village, "Gezien in de streekkrant", "DE VERRASSING VAN VALMORET. Wie had gedacht dat het verwaarloosde wijnhuis aan de heuvel weer wijn van naam zou maken? Reserveer op tijd, want {domein} is ontdekt.", {M::Reputation, 0, 40}},
		{"post_parijs", MailKind::Post, P::Village, "Een kaart uit Parijs", "Uw wijn stond gisteren op tafel in Parijs. Mijn man zegt nooit iets over wijn. Hij zei: 'Hé.' Wij zijn dertig jaar getrouwd, dus geloof mij, dat is een compliment.", {M::Reputation, 0, 65}},
		{"post_legende", MailKind::Post, P::Josiane, "Het nieuwe dorpsbord", "De gemeenteraad heeft gestemd. Onder 'Valmoret' staat vanaf vandaag op het bord: 'Village de Marguerite'. Bernard Lacroix stemde vóór. Hij wilde dat ik erbij zette dat het hem niets kon schelen.", {M::Reputation, 0, 90}},
		{"post_epiloog", MailKind::Letter, P::Mamie, "Voor als alles gelukt is", "Delmas moest deze envelop bewaren tot het domein af was. Ik wist dat hij hem ooit zou versturen. Ik heb je dit huis niet gegeven omdat het je iets zou opleveren. Ik gaf het je omdat je als kind altijd een druif in je zak had als je naar huis ging. Je dacht dat ik het niet zag. Blijf zo lang je wilt.", {M::QuestsDone, 0, 31}},
	};
	return all;
}

// ---------------------------------------------------------------- clients of the restaurant orders

static const std::vector<ClientInfo>& clients()
{
	// The names match the ones that Sim::rollContracts uses.
	static const std::vector<ClientInfo> all = {
		{"Café du Pont", "Marcel", "Een bruin café bij de brug. Marcel telt de flessen altijd twee keer na.", "Allemaal heel, allemaal op tijd. Ik heb ze twee keer geteld.", "Ik tel jouw dozen niet meer na. Dat doe ik verder bij niemand.", "Ik stond met een vol café en lege glazen. Dat onthoud ik."},
		{"Restaurant La Treille", "Chef Aurélie Simon", "Kleine kaart, grote ambities. Chef Simon zoekt wijn met karakter.", "Deze past precies bij de eend. Dank je.", "Ik schrijf mijn kaart nu om jouw wijn heen. Laat me niet zitten.", "Ik heb vanavond water bij de eend geschonken. Water."},
		{"Hôtel des Vignes", "Monsieur Bertin", "Een net hotel met veel bruiloften en weinig humor.", "De levering voldeed in alle opzichten. Onze waardering.", "Wij hebben u opgenomen in de lijst van vaste leveranciers. Die lijst is kort.", "De directie heeft uw afwezigheid genoteerd."},
		{"Bistro Chez Colette", "Colette", "Het hart van Valmoret. Colette schenkt alleen wat ze zelf drinkt.", "Een doos is al op. Ik zeg niet door wie.", "Jouw wijn is vanaf nu de huiswijn. Je oma zou het vreemd vinden als het anders was.", "Ik heb iedereen verteld dat je ziek was. Ben je ziek?"},
		{"Slagerij Morel", "Jean-Pierre Morel", "Verkoopt wijn naast de worst. Betaalt soms een worst extra.", "Goed spul. De droge worst in de doos is voor jou.", "Voor jou snijd ik voortaan het beste stuk af. Afgesproken?", "Geen wijn, geen worst."},
		{"Wijnhandel De Kurk, Utrecht", "Marieke", "Een Nederlandse winkel die van kleine domeinen houdt.", "Alles goed aangekomen! De klanten zijn blij en de regen valt mee.", "We hebben een eigen plank voor jullie gemaakt, met een foto van het huis erbij.", "De plank is leeg. Er staat nu een plant op."},
		{"Château-hotel Montclair", "Madame de Montclair", "Kroonluchters, zilver en een strenge gastvrouw.", "Uw wijn heeft aan tafel niet misstaan. Dat is veel gezegd.", "U mag mij voortaan Hortense noemen. Schriftelijk, althans.", "In dit huis wacht men niet op wijn. Wijn wacht op ons."},
		{"Brasserie Lyonnaise", "Farid en Paul", "Altijd vol, altijd luid. Ze bestellen veel en snel.", "Perfect! Kun je de volgende keer dubbel zoveel brengen?", "We hebben jullie naam op het raam laten schilderen. Er zit een spelfout in, sorry.", "Vrijdagavond zonder wijn. Weet je hoe dat klinkt? Stil!"},
		{"Wijnbar Vino, Antwerpen", "Lotte", "Een hippe bar waar alles op krijtborden staat.", "Amai, dat was er snel door. Merci!", "Jullie staan nu vast op het krijtbord, met een tekening van het huis.", "Ik heb jullie naam van het bord moeten vegen. Pijnlijk."},
		{"Traiteur Dubois", "Sylvie Dubois", "Verzorgt feesten in het hele dal en vergeet nooit een gezicht.", "De bruid huilde. Van geluk, denk ik. In elk geval dank!", "Bij elk feest vraag ik voortaan eerst jou.", "Tachtig gasten en geen druppel. Ik heb limonade geserveerd."},
		{"Le Petit Bouchon", "Nadia Ferrand", "Twaalf stoelen en een wachtlijst van een maand.", "Twaalf stoelen, twaalf lege glazen. Mooi teken.", "Er is een stoel voor jou gereserveerd. Altijd.", "Mijn gasten wachten een maand op een tafel. Ik wacht niet op wijn."},
		{"Sommelier A. Renard", "A. Renard", "Niemand weet waar de A voor staat. Proeft blind en vergist zich nooit.", "Kersen, natte steen, een vleugje schuur. Uitstekend.", "Ik heb voor het eerst in tien jaar een fles voor mezelf gehouden.", "Ik proefde teleurstelling. Heel lange afdronk."},
	};
	return all;
}

static const std::vector<RivalInfo>& rivals()
{
	static const std::vector<RivalInfo> all = {
		{"Domaine Lacroix", "Réserve Henri", 89, 3.5f, 0.35f},
		{"Château Montclair", "Grande Cuvée", 85, 4, 0.3f},
		{"Clos des Hirondelles", "Vieilles Vignes", 81, 5, 0.4f},
		{"Domaine Bonnefoy", "Tradition", 77, 4, 0.2f},
		{"Mas du Renard", "Les Galets", 74, 6, 0.5f},
		{"Cave de Valmoret", "Cuvée du Village", 69, 4, 0.1f},
		{"Domaine Pascal & Zoon", "Première", 63, 8, 0.8f},
	};
	return all;
}

// ---------------------------------------------------------------- events

static const std::vector<EventInfo>& events()
{
	static const std::vector<EventInfo> all = {
		// Story events, started by a quest or by another event.
		{"bernard_kennismaking", P::Bernard, "Een man bij het hek",
			"'Dus jij bent het kleinkind.' Een grote man leunt over de muur en kijkt naar je handen, niet naar je gezicht. 'Lacroix. Hiernaast. Ik geef je tot de winter.'",
			0, {}, 0, Once, {
				{"Nodig hem uit voor een glas", 0, 1, 1, {"Hij proeft, zwijgt lang en zet het glas voorzichtig neer. 'Van je oma,' zegt hij. Dan loopt hij weg, maar minder snel dan hij kwam.", {{Do::Friendship, 12, Who(P::Bernard)}}}, {}},
				{"'We zien wel wie er in de winter nog staat'", 0, 0, 1, {"Even denk je dat hij boos wordt. Dan lacht hij, kort, alsof hij het lang niet gedaan heeft. 'Je lijkt op haar.'", {{Do::Friendship, 5, Who(P::Bernard)}, {Do::Reputation, 1}}}, {}},
				{"Knik en ga door met werken", 0, 0, 1, {"Hij blijft nog een tijdje staan kijken. Als je omkijkt, is hij weg.", {}}, {}}}},
		{"lacroix_bod", P::Bernard, "Een bod op de oude stokken",
			"Bernard legt een envelop op de tafel. 'Voor die drie veldjes bij de oprit. Alleen de stokken. Je krijgt er meer voor dan ze waard zijn.' Hij kijkt je niet aan. 'Mijn vader had het er altijd over.'",
			0, {}, 0, Once, {
				{"Vraag wat zijn vader vertelde", 0, 0, 1, {"'Dat ze eerlijk gedeeld zouden worden. En dat ze nooit gedeeld zijn.' Hij pakt de envelop weer op. 'Vraag het je oma.' Hij schrikt van zijn eigen woorden. Misschien staat er iets in haar dagboek.", {{Do::Friendship, 10, Who(P::Bernard)}}}, {}},
				{"Laat hem een stek meenemen", 0, 0, 1, {"Hij houdt de stek vast alsof het glas is. Een uur later staat er een man met een kruiwagen vol mest aan het hek. 'Van Lacroix,' zegt hij. 'Hij zei dat ik er niets bij moest zeggen.'", {{Do::Friendship, 18, Who(P::Bernard)}, {Do::Fertility, 0.3f, 4}}}, {}},
				{"Ze zijn niet te koop", 0, 0, 1, {"'Dat zei zij ook altijd.' Hij laat de deur open staan als hij weggaat.", {{Do::Friendship, -4, Who(P::Bernard)}}}, {}}}},
		{"lacroix_stekken", P::Bernard, "De belofte",
			"Zes velden met oma's druif. Bernard staat weer bij de muur, op de plek waar ooit de eerste stok groeide. In je hand heb je oma's dagboek. De helft was altijd voor hen.",
			0, {}, 0, Once, {
				{"Geef hem de helft van de nieuwe stekken", 0, 0, 1, {"Hij leest de bladzijde twee keer. Dan neemt hij zijn pet af. 'Vigne de Marguerite,' zegt hij. 'Hij had het al ingevuld.' De week daarna staan zijn mensen op jouw land te helpen, en niemand heeft het over geld.", {{Do::Friendship, 60, Who(P::Bernard)}, {Do::Reputation, 8}, {Do::ClearPlots, 4}}, "lacroix_feest", 10}, {}},
				{"Verkoop hem stekken voor een eerlijke prijs", 0, 0, 1, {"Hij betaalt zonder af te dingen. Bij Bernard is dat bijna een omhelzing.", {{Do::Money, 400}, {Do::Friendship, 15, Who(P::Bernard)}}}, {}},
				{"Houd het ras voor jezelf", 0, 0, 1, {"Je zegt niets over het dagboek. Hij knikt, alsof hij het al wist. De druif blijft van jou alleen, en dat staat goed op het etiket.", {{Do::Friendship, -15, Who(P::Bernard)}, {Do::Demand, 0.4f, V(Variety::Mamie)}}}, {}}}},
		{"lacroix_feest", P::Bernard, "Twee domeinen, één tafel",
			"Bernard heeft een tafel precies over de grens gezet, met de poten aan twee kanten. 'Mijn vader en jouw oma dronken hier hun laatste glas,' zegt hij. 'Ik vond dat er nog een bij hoorde.'",
			0, {}, 0, Once, {
				{"Breng de oudste fles mee", 0, 1, 1, {"De fles is te oud en de wijn smaakt naar kurk en regen. Jullie drinken hem helemaal leeg.", {{Do::Friendship, 15, Who(P::Bernard)}, {Do::Reputation, 4}}}, {}},
				{"Schuif aan", 0, 0, 1, {"Het wordt laat. Bernard vertelt over de winter van de grote vorst, en over een jas die nooit terugkwam.", {{Do::Friendship, 10, Who(P::Bernard)}, {Do::Reputation, 2}}}, {}}}},
		{"cuvee_feest", P::Village, "De Cuvée Marguerite",
			"Het hele dorp staat op de binnenplaats. Colette heeft glazen meegenomen, Théo heeft de lampen opgehangen en Madame Fournier doet alsof er iets in haar oog zit. Iedereen kijkt naar jou.",
			0, {}, 0, Once, {
				{"Proost op oma", 0, 6, 1, {"'Op Marguerite!' Het echoot tegen de heuvel. Even lijkt het of er in de keuken iemand meelacht.", {{Do::Reputation, 10}, {Do::Demand, 0.4f, V(Variety::Mamie)}, {Do::Friendship, 25, Who(P::Village)}}}, {}},
				{"Proost op het dorp", 0, 0, 1, {"Er wordt gezongen tot het licht wordt. De burgemeester wil dit elk jaar doen.", {{Do::Reputation, 6}, {Do::Friendship, 25, Who(P::Village)}, {Do::Friendship, 15, Who(P::Josiane)}}}, {}}}},
		{"pepin_waakt", P::Village, "Pépin slaat alarm",
			"Midden in de nacht blaft Pépin het hele huis wakker. In het licht van de zaklamp zie je nog net drie zwijnen de heuvel op rennen. De hond kijkt alsof hij er dertig heeft weggejaagd.",
			0, {}, 0, Once, {
				{"Geef hem de rest van het stoofvlees", 0, 0, 1, {"Hij slaapt de volgende dag tot twaalf uur. Verdiend. Je velden zijn ongeschonden.", {{Do::Health, 0.05f, 0}, {Do::Reputation, 1}}}, {}}}},
		{"film_premiere", P::Village, "De film is uit",
			"De film draait in de grote steden. Jouw huis is vier minuten in beeld. In de film woont er een vampier, maar hij heeft wel een uitstekende wijnkelder.",
			0, {}, 0, 200, {
				{"Maak er een speciaal etiket van", 60, 0, 0.75f, {"De flessen met de vleermuis zijn niet aan te slepen.", {{Do::Money, 260}, {Do::Demand, 0.25f, -1}}}, {"Er blijken weinig vampierliefhebbers in de streek te wonen. Je hebt nog voor jaren etiketten.", {{Do::Reputation, 1}}}},
				{"Geniet van de reclame", 0, 0, 1, {"Er staan nu elke week mensen bij het hek om een foto te maken.", {{Do::Reputation, 4}}}, {}}}},
		{"pad_klaar", P::Josiane, "Wandelaars!",
			"Het wandelpad is open en het is er drukker dan iemand had verwacht. De wandelaars hebben dorst en kijken verlangend naar je huis.",
			0, {}, 0, Once, {
				{"Zet een tafel met wijn langs het pad", 0, 6, 1, {"'Neem een glas, gooi geld in het blik.' Er zit meer in het blik dan je had durven vragen.", {{Do::Money, 130}, {Do::Reputation, 3}}}, {}},
				{"Zwaai vriendelijk", 0, 0, 1, {"Ze zwaaien terug. Een jongen roept dat het hier op een schilderij lijkt.", {{Do::Reputation, 1}}}, {}}}},

		// Spring.
		{"vorstwacht", P::Bernard, "De nacht van de vuren",
			"Het gaat vriezen. In het hele dal sjouwen mensen met hout en oude vaten. Bernard roept over de muur: 'Steken we samen aan, dan blijft de warmte hangen!'",
			Spring, {{M::FrostTomorrow, 0, 1}, {M::Planted, 0, 3}}, 60, 20, {
				{"Koop stookhout en waak mee", 40, 0, 0.85f, {"Om vier uur 's nachts ziet het dal eruit als een sterrenhemel. Tegen de ochtend is het min één en leven je knoppen nog.", {{Do::Crop, 1.3f, 0}, {Do::Friendship, 8, Who(P::Bernard)}}}, {"De wind draait en blaast de warmte weg. Jullie hebben alles gedaan wat je kon.", {{Do::Friendship, 8, Who(P::Bernard)}, {Do::Crop, 1.1f, 0}}}},
				{"Blijf zelf op en stook snoeihout", 0, 0, 0.5f, {"Je ruikt een week naar rook, maar een deel van de knoppen is gered.", {{Do::Crop, 1.15f, 0}}}, {"Het hout is te nat. Je hebt vooral jezelf warm gehouden.", {}}},
				{"Ga slapen en hoop op het beste", 0, 0, 1, {"'s Ochtends ligt er een dunne witte laag over het dal.", {}}, {}}}},
		{"bijenzwerm", P::Lucie, "Een zwerm in de schoorsteen",
			"Er komt gezoem uit de schoorsteen. Heel veel gezoem. Lucie staat al op de oprit met een mand. 'Niet stoken! Dat zijn duizenden kleine tuinhulpen!'",
			Spring, {{M::Day, 0, 4}}, 10, 60, {
				{"Laat Lucie de zwerm vangen", 0, 0, 1, {"Ze praat zachtjes tegen de schoorsteen tot de mand vol is. De bijen krijgen een plek bij jouw stokken, en je krijgt een pot honing.", {{Do::Crop, 1.06f, 0}, {Do::Friendship, 12, Who(P::Lucie)}}}, {}},
				{"Steek de haard aan", 0, 0, 1, {"Het gezoem stopt. Lucie zegt niets, en dat is erger dan als ze iets had gezegd.", {{Do::Friendship, -15, Who(P::Lucie)}}}, {}}}},
		{"mestkar", P::Theo, "Een kar vol geluk",
			"Théo rijdt achteruit je erf op met een dampende aanhanger. 'Oude paardenmest! Een buitenkans! Je went aan de geur!'",
			Spring | Autumn, {{M::Planted, 0, 2}}, 9, 48, {
				{"Koop de hele kar", 30, 0, 1, {"Je velden zijn er blij mee. Je buren iets minder, en het onkruid juist weer wel.", {{Do::Fertility, 0.35f, 5}, {Do::Weeds, 0.08f, 5}}}, {}},
				{"Nee, dank je", 0, 0, 1, {"Hij rijdt door naar Bernard. De geur blijft bij jou.", {}}, {}}}},
		{"bodemstudent", P::Village, "Een student met een schepje",
			"Een studente uit Montpellier vraagt of ze kuiltjes mag graven. 'Voor mijn scriptie over oude wijngrond. U krijgt de resultaten!'",
			Growing, {{M::Planted, 0, 3}}, 7, Once, {
				{"Laat haar graven", 0, 0, 1, {"Ze stuurt je een kaart van veertig bladzijden. Op bladzijde drie staat precies wat je grond nodig heeft.", {{Do::Fertility, 0.18f, 0}, {Do::Reputation, 1}}}, {}},
				{"Liever geen kuilen", 0, 0, 1, {"Ze gaat naar Bernard. Je ziet haar de hele middag vrolijk graven.", {{Do::Friendship, 2, Who(P::Bernard)}}}, {}}}},
		{"wandelpad", P::Josiane, "Een pad door het dal",
			"De burgemeester vouwt een kaart uit op je keukentafel. De streek krijgt een wandelpad, en de mooiste route loopt precies langs jouw velden.",
			Spring | Summer, {{M::Day, 0, 30}, {M::Reputation, 0, 12}}, 8, Once, {
				{"Geef toestemming", 0, 0, 1, {"Josiane schudt je hand zo hard dat je koffie omvalt. Over een paar weken komen de eerste wandelaars.", {{Do::Friendship, 14, Who(P::Josiane)}, {Do::Reputation, 2}}, "pad_klaar", 14}, {}},
				{"Dat is me te druk", 0, 0, 1, {"Ze vouwt de kaart weer op. Verkeerd om, dus ze is teleurgesteld.", {{Do::Friendship, -8, Who(P::Josiane)}}}, {}}}},

		// Summer.
		{"droogte", P::Josiane, "De put staat laag",
			"Al weken geen regen van betekenis. De gemeente vraagt iedereen om zuinig te zijn met water. Je stokken laten hun blad hangen.",
			Summer, {{M::DryPlots, 0, 2}}, 22, 24, {
				{"Laat een tankwagen komen", 45, 0, 1, {"De chauffeur doet er de hele nacht over. In de ochtend ruikt je land naar regen.", {{Do::Moisture, 0.45f, 0}}}, {}},
				{"Vraag of je water uit de vijver van Bernard mag", 0, 0, 0.6f, {"'Neem maar,' bromt hij. 'Mijn eenden zwemmen toch liever ondiep.'", {{Do::Moisture, 0.35f, 0}, {Do::Friendship, 4, Who(P::Bernard)}}}, {"'Ik heb zelf ook stokken,' zegt hij. Daar is weinig tegen in te brengen.", {{Do::Friendship, -2, Who(P::Bernard)}}}},
				{"Wacht op regen", 0, 0, 1, {"De lucht blijft blauw. Mooi weer, als je geen boer bent.", {{Do::Moisture, -0.08f, 0}}}, {}}}},
		{"dorpsfeest", P::Josiane, "Quatorze juillet",
			"Op het plein hangen al vlaggetjes. Josiane zoekt nog iemand die wijn schenkt bij het dorpsfeest. 'Je oma deed het elk jaar. Ik zeg het maar even.'",
			Summer, {{M::Day, 0, 14}}, 16, 44, {
				{"Schenk twaalf flessen", 0, 12, 1, {"Aan het eind van de avond zingt het hele plein. Je naam zit in het derde couplet.", {{Do::Reputation, 5}, {Do::Friendship, 12, Who(P::Josiane)}, {Do::Friendship, 10, Who(P::Village)}}}, {}},
				{"Betaal mee aan het vuurwerk", 50, 0, 1, {"Het vuurwerk duurt vier minuten en is het onderwerp van gesprek voor vier maanden.", {{Do::Reputation, 3}, {Do::Friendship, 6, Who(P::Josiane)}}}, {}},
				{"Kom alleen kijken", 0, 0, 1, {"Je danst met Colette en verliest een schoen.", {{Do::Friendship, 3, Who(P::Colette)}}}, {}}}},
		{"fietsers", P::Village, "Verdwaalde fietsers",
			"Vier fietsers staan bezweet op je oprit met een kaart van een heel ander dal. Ze kijken eerst naar het huis, dan naar de waterpomp, en dan heel lang naar de schaduw.",
			Spring | Summer | Autumn, {{M::Day, 0, 8}}, 11, 40, {
				{"Zet een fles en glazen op tafel", 0, 2, 1, {"Ze blijven drie uur. Bij het afscheid laten ze geld onder de fles liggen en een foto van jullie staat 's avonds overal op internet.", {{Do::Money, 45}, {Do::Reputation, 2}}}, {}},
				{"Wijs ze de weg", 0, 0, 1, {"Je tekent de route op hun kaart. Een kwartier later fietsen ze de andere kant op voorbij, maar wel vrolijk.", {{Do::Friendship, 2, Who(P::Village)}}}, {}}}},
		{"meeldauw", P::Fournier, "Het ruikt hier naar paddenstoelen",
			"Madame Fournier staat ongevraagd tussen je stokken en draait een blad om. 'Dit wordt meeldauw. Vandaag zie je niets. Over drie dagen zie je alles.'",
			Spring | Summer, {{M::Planted, 0, 4}}, 12, 40, {
				{"Spuit meteen alles met koper", 40, 0, 1, {"De bladeren zien een week lang blauw. Daarna zien ze groen, en dat was de bedoeling.", {{Do::Disease, -0.35f, 0}, {Do::Friendship, 4, Who(P::Fournier)}}}, {}},
				{"Haal de zieke bladeren met de hand weg", 0, 0, 0.55f, {"Je rug doet pijn, maar je was op tijd.", {{Do::Disease, -0.15f, 0}}}, {"Je hebt er een paar gemist. Het waren de verkeerde.", {{Do::Disease, 0.12f, 3}}}},
				{"Het zal wel meevallen", 0, 0, 1, {"Drie dagen later zie je alles.", {{Do::Disease, 0.18f, 4}}}, {}}}},
		{"spuitnevel", P::Bernard, "Een wolk over de muur",
			"Bernard was aan het spuiten toen de wind draaide. Langs de grens hangen je bladeren er slap bij. Hij staat aan de andere kant van de muur en weet het heel goed.",
			Spring | Summer, {{M::Planted, 0, 3}}, 9, 70, {
				{"Eis een schadevergoeding", 0, 0, 1, {"Hij telt het geld uit op de muur, briefje voor briefje, zonder iets te zeggen.", {{Do::Money, 110}, {Do::Friendship, -12, Who(P::Bernard)}, {Do::Health, -0.12f, 2}}}, {}},
				{"Vraag of hij helpt met opknappen", 0, 0, 1, {"Hij komt met zijn eigen gereedschap en werkt twee dagen door. Je leert er meer van dan uit een boek.", {{Do::Friendship, 9, Who(P::Bernard)}, {Do::Health, 0.05f, 2}}}, {}},
				{"Laat het zo", 0, 0, 1, {"'Kan gebeuren,' roep je. Hij tikt tegen zijn pet.", {{Do::Friendship, 6, Who(P::Bernard)}, {Do::Health, -0.12f, 2}}}, {}}}},
		{"kaoline", P::Lucie, "Zonnebrand voor druiven",
			"Lucie wijst naar de lucht. 'Morgen kun je op de stenen een ei bakken. In het zuiden spuiten ze witte klei op de druiven. Net zonnebrand.'",
			Summer, {{M::HeatTomorrow, 0, 1}, {M::Planted, 0, 3}}, 26, 30, {
				{"Koop een zak witte klei", 35, 0, 1, {"Je wijngaard ziet eruit alsof het gesneeuwd heeft. Maar er verbrandt niets.", {{Do::Health, 0.06f, 0}, {Do::Moisture, 0.2f, 0}, {Do::Friendship, 4, Who(P::Lucie)}}}, {}},
				{"Begin om vijf uur en geef extra water", 0, 0, 0.7f, {"Om elf uur ben je klaar en ga je zelf ook in de schaduw liggen.", {{Do::Moisture, 0.25f, 0}}}, {"De zon wint. Het water is verdampt voor het de wortels bereikt.", {}}},
				{"Druiven houden van zon", 0, 0, 1, {"Tot op zekere hoogte. Die hoogte was gisteren.", {{Do::Health, -0.06f, 0}}}, {}}}},

		// Autumn.
		{"zwijnen", P::Bernard, "Sporen tussen de rijen",
			"Omgewoelde aarde, afgeknaagde trossen en een heel duidelijke afdruk van een snuit. 'Everzwijnen,' zegt Bernard. 'Ze houden van Merlot. Ze hebben geen smaak, maar wel honger.'",
			Summer | Autumn, {{M::Planted, 0, 3}}, 15, 48, {
				{"Koop schrikdraad", 45, 0, 1, {"De eerste nacht hoor je één verontwaardigde gil. Daarna is het stil.", {{Do::Friendship, 2, Who(P::Bernard)}}}, {}},
				{"Houd de wacht met een pan en een pollepel", 0, 0, 0.6f, {"Je maakt zoveel lawaai dat er tot in het dorp licht aangaat. De zwijnen komen niet terug.", {{Do::Reputation, 1}}}, {"Rond drie uur val je in slaap. Rond vier uur eten ze.", {{Do::Crop, 0.75f, 2}}}},
				{"Doe niets", 0, 0, 1, {"Ze nemen de hele familie mee.", {{Do::Crop, 0.65f, 3}}}, {}}}},
		{"studenten", P::Village, "Handen gezocht, handen gevonden",
			"Een busje met studenten stopt bij het hek. Ze willen een dag werken in ruil voor eten, een slaapplek in het hooi en een verhaal om thuis te vertellen.",
			Spring | Autumn, {{M::Day, 0, 10}}, 10, 48, {
				{"Kook een grote pan en zet ze aan het werk", 25, 0, 1, {"Ze zingen vals en werken hard. Aan het eind van de dag ligt er een veld klaar dat gisteren nog een oerwoud was.", {{Do::ClearPlots, 1}}}, {}},
				{"Kook een grote pan en schenk er wijn bij", 25, 3, 1, {"Het werk gaat iets langzamer en het zingen iets harder. Ze vertellen thuis alles over {domein}.", {{Do::ClearPlots, 1}, {Do::Reputation, 2}}}, {}},
				{"Er is nu geen werk", 0, 0, 1, {"Ze rijden door, met een muziekje dat je de rest van de dag in je hoofd hebt.", {}}, {}}}},
		{"weddenschap", P::Bernard, "Een weddenschap",
			"'Mijn neus zegt dat het morgen gaat regenen,' zegt Bernard. 'En mijn neus heeft altijd gelijk. Durf je er geld op te zetten?'",
			Autumn, {{M::Money, 0, 150}}, 8, 60, {
				{"Zet in op droog weer", 40, 0, 0.5f, {"Geen druppel. Bernard betaalt en geeft zijn neus de schuld.", {{Do::Money, 80}, {Do::Friendship, 5, Who(P::Bernard)}}}, {"Om zes uur 's ochtends klettert het op het dak. Je hoort hem lachen tot over de muur.", {{Do::Friendship, 7, Who(P::Bernard)}}}},
				{"'Ik wed niet tegen een neus van dat formaat'", 0, 0, 1, {"Hij kijkt je strak aan. Dan buldert hij van het lachen.", {{Do::Friendship, 4, Who(P::Bernard)}}}, {}}}},
		{"oogstfeest", P::Fournier, "Na de laatste kist",
			"De laatste druiven zijn binnen. {werker} vraagt voorzichtig of er vroeger ook een oogstfeest was. Madame Fournier zucht. 'Dagenlang.'",
			Autumn, {{M::Workers, 0, 2}, {M::Harvests, 0, 3}}, 16, 44, {
				{"Dek de lange tafel", 60, 6, 1, {"Er wordt gegeten, gedanst en iemand valt in de fontein. De volgende dag werkt iedereen met hoofdpijn, maar harder dan ooit.", {{Do::Skill, 0.06f}, {Do::Reputation, 3}, {Do::Friendship, 6, Who(P::Fournier)}}}, {}},
				{"Geef iedereen een fles mee naar huis", 0, 4, 1, {"Een klein gebaar, maar het blijft hangen.", {{Do::Skill, 0.03f}}}, {}},
				{"Er is geen tijd voor een feest", 0, 0, 1, {"Het wordt stil in de schuur. Iemand hangt een slinger weer af.", {{Do::Skill, -0.02f}}}, {}}}},
		{"schoolklas", P::Josiane, "Vijfentwintig kleine plukkers",
			"De basisschool wil een dag komen kijken hoe wijn wordt gemaakt. De juf belooft dat de kinderen niets zullen aanraken. Jullie weten allebei dat dat niet waar is.",
			Spring | Autumn, {{M::Planted, 0, 4}}, 9, 60, {
				{"Welkom!", 0, 0, 1, {"Er zijn wat trossen verdwenen en drie kinderen willen later wijnmaker worden. Of brandweerman.", {{Do::Reputation, 2}, {Do::Friendship, 8, Who(P::Josiane)}, {Do::Crop, 0.96f, 3}}}, {}},
				{"Een ander jaar misschien", 0, 0, 1, {"Ze gaan naar de kaasboerderij. Die is ook leuk, zegt de juf, maar minder.", {{Do::Friendship, -3, Who(P::Josiane)}}}, {}}}},

		// Winter.
		{"dakpannen", P::Theo, "Pannen op de binnenplaats",
			"Het heeft de hele nacht gestormd. Er liggen elf dakpannen op de binnenplaats en eentje steekt rechtop in een bloempot.",
			Winter, {{M::Day, 0, 20}}, 13, 48, {
				{"Laat het dak meteen maken", 60, 0, 1, {"Théo fluit op het dak en gooit de pan uit de bloempot er als laatste op. Alles is weer dicht.", {{Do::Friendship, 4, Who(P::Theo)}}}, {}},
				{"Span zelf een zeil", 0, 0, 0.5f, {"Het klappert, maar het houdt tot de lente.", {}}, {"Het zeil hangt nu bij Bernard in de boom. Er is water in de voorraad gelopen.", {{Do::Bottles, -6}}}},
				{"Zet er een pan onder", 0, 0, 1, {"Net als oma. Helaas lekt het op meer plekken dan je pannen hebt.", {{Do::Bottles, -4}, {Do::Reputation, -1}}}, {}}}},
		{"kerstmarkt", P::Colette, "De kerstmarkt",
			"Op het plein staan houten kraampjes en Colette heeft er twee gereserveerd. 'Een voor mijn soep en een voor jouw wijn. Warm of koud, het gaat allemaal op.'",
			Winter, {{M::BottlesInStock, 0, 12}}, 20, 44, {
				{"Neem twaalf flessen mee", 0, 12, 1, {"Je vingers zijn bevroren, maar je kraam is leeg. Colette deelt haar soep met je.", {{Do::Money, 170}, {Do::Friendship, 8, Who(P::Colette)}}}, {}},
				{"Help Colette met de soep", 0, 0, 1, {"Je hebt nog nooit zoveel uien gezien.", {{Do::Friendship, 10, Who(P::Colette)}, {Do::Money, 25}}}, {}},
				{"Blijf bij de haard", 0, 0, 1, {"Je hoort de muziek van het plein tot in je keuken.", {}}, {}}}},
		{"veiling", P::Josiane, "Flessen voor het goede doel",
			"De school heeft een nieuw dak nodig. Josiane organiseert een veiling en vraagt alle domeinen om een kistje. Bernard heeft al toegezegd. Dat laat ze heel toevallig vallen.",
			Winter, {{M::Year, 0, 2}, {M::Bottled, 0, 1}}, 12, 60, {
				{"Geef zes flessen", 0, 6, 1, {"Er wordt tegen elkaar op geboden tot de veilingmeester zijn hamer laat vallen. Het dak komt er.", {{Do::Reputation, 5}, {Do::Friendship, 12, Who(P::Village)}, {Do::Friendship, 6, Who(P::Josiane)}}}, {}},
				{"Doneer wat geld", 50, 0, 1, {"Je naam komt op een dakpan te staan. Echt waar.", {{Do::Reputation, 2}, {Do::Friendship, 6, Who(P::Village)}}}, {}},
				{"Dit jaar niet", 0, 0, 1, {"Josiane begrijpt het. Bernard kijkt tevreden.", {{Do::Friendship, -4, Who(P::Village)}}}, {}}}},
		{"omas_graf", P::Fournier, "De eerste sneeuw",
			"Madame Fournier staat in haar goede jas bij de deur. 'Het is vandaag haar verjaardag,' zegt ze. 'Ik ga elk jaar even langs. Je mag mee. Het hoeft niet.'",
			Winter, {{M::Day, 0, 40}}, 40, Once, {
				{"Ga mee en neem een fles van oma mee", 0, 1, 1, {"Jullie schenken drie glazen in. Het derde zetten jullie in de sneeuw. 'Te warm geserveerd, zou ze zeggen,' zegt Fournier, en dan lachen jullie allebei.", {{Do::Friendship, 20, Who(P::Fournier)}, {Do::Reputation, 1}}}, {}},
				{"Ga mee", 0, 0, 1, {"Er ligt al een takje op de steen. Van een wijnstok. Fournier zegt niet van wie, maar er lopen voetstappen naar het land van Lacroix.", {{Do::Friendship, 12, Who(P::Fournier)}, {Do::Friendship, 4, Who(P::Bernard)}}}, {}},
				{"Vandaag lukt het niet", 0, 0, 1, {"Ze knikt. 'Volgend jaar dan.'", {}}, {}}}},

		// Any season.
		{"slijpsteen", P::Theo, "Théo's wondersteen",
			"'Kijk!' Théo houdt een grijze steen omhoog. 'Echte leisteen uit de Ardennen. Hiermee snijden je scharen door alles. Zelfs door Bernards humeur.'",
			Always, {{M::Workers, 0, 1}}, 8, Once, {
				{"Koop de steen", 35, 0, 1, {"Het klinkt als onzin, maar iedereen werkt er merkbaar lichter door.", {{Do::Skill, 0.05f}, {Do::Friendship, 6, Who(P::Theo)}}}, {}},
				{"Een steen is een steen", 0, 0, 1, {"'Dat zei je oma ook,' zegt Théo, 'en toen kocht ze er twee.'", {}}, {}}}},
		{"opslag", P::Fournier, "{werker} wil iets vragen",
			"{werker} draait een pet rond in de handen. Het werk is zwaar en een domein verderop betaalt een bonus. 'Ik blijf liever hier,' klinkt het, 'maar ik moet het toch vragen.'",
			Always, {{M::Workers, 0, 1}, {M::Day, 0, 24}}, 12, 36, {
				{"Geef een bonus", 50, 0, 1, {"De pet gaat weer op. De volgende ochtend is {werker} er als eerste.", {{Do::Skill, 0.05f}}}, {}},
				{"Zeg eerlijk dat het nu niet kan", 0, 0, 0.6f, {"'Dank je dat je het gewoon zegt.' Een eerlijk antwoord is hier ook iets waard.", {{Do::Skill, 0.01f}}}, {"Er komt een knik, maar het enthousiasme is weg.", {{Do::Skill, -0.03f}}}},
				{"Doe alsof je het niet hoort", 0, 0, 1, {"Dat werkt bij druiven. Niet bij mensen.", {{Do::Skill, -0.05f}}}, {}}}},
		{"werkersidee", P::Fournier, "{werker} heeft een idee",
			"'Bij mijn vorige domein bonden we de ranken hoger op,' zegt {werker}. 'Meer zon, meer lucht. Mag ik het proberen?' Fournier rolt met haar ogen, maar ze luistert wel.",
			Spring | Summer, {{M::Workers, 0, 1}, {M::Planted, 0, 4}}, 11, 48, {
				{"Probeer het overal", 0, 0, 0.65f, {"Het ziet er raar uit en het werkt uitstekend. Fournier noemt het 'altijd al haar idee'.", {{Do::Health, 0.1f, 0}, {Do::Skill, 0.03f}}}, {"De eerste windstoot trekt de helft los.", {{Do::Health, -0.05f, 4}, {Do::Skill, 0.02f}}}},
				{"Begin met een paar velden", 0, 0, 1, {"Verstandig. De stokken staan er een stuk frisser bij.", {{Do::Health, 0.1f, 3}, {Do::Skill, 0.02f}}}, {}},
				{"We doen het zoals altijd", 0, 0, 1, {"Fournier knikt goedkeurend. {werker} iets minder.", {{Do::Friendship, 3, Who(P::Fournier)}}}, {}}}},
		{"journalist", P::Village, "Een notitieblok aan de deur",
			"Een journaliste van de streekkrant wil een stuk schrijven over 'het huis dat wakker werd'. Ze kijkt langs je heen naar de binnenplaats en maakt al aantekeningen.",
			Always, {{M::Reputation, 0, 15}}, 11, 70, {
				{"Geef een rondleiding met proeverij", 0, 2, 0.8f, {"Een hele pagina, met foto. 'Hier proef je dat iemand van zijn grond houdt.'", {{Do::Reputation, 6}, {Do::Demand, 0.12f, -1}}}, {"Ze stapt in een mestput. Het stuk heet 'Een geurig bezoek'.", {{Do::Reputation, -1}}}},
				{"Vertel alleen over oma", 0, 0, 1, {"Het wordt een klein, warm stukje op pagina zes. Colette hangt het op in de bistro.", {{Do::Reputation, 3}, {Do::Friendship, 4, Who(P::Village)}}}, {}},
				{"Geen tijd", 0, 0, 1, {"Ze schrijft dan maar over Bernard.", {{Do::Friendship, 2, Who(P::Bernard)}}}, {}}}},
		{"influencer", P::Village, "Zoek het licht",
			"Iemand met een heel grote hoed wil filmen tussen je stokken. 'Ik heb twee miljoen volgers! Je krijgt gratis aandacht. Heb je ook drie flessen? En een ezel?'",
			Growing, {{M::Reputation, 0, 10}, {M::BottlesInStock, 0, 3}}, 9, 80, {
				{"Drie flessen, geen ezel", 0, 3, 0.65f, {"Het filmpje gaat de wereld over. Vooral het stuk waarin de hoed wegwaait.", {{Do::Demand, 0.25f, -1}, {Do::Reputation, 3}}}, {"In het filmpje heet je huis 'Domaine Margarine'.", {{Do::Reputation, 1}}}},
				{"Liever niet", 0, 0, 1, {"De hoed vertrekt naar het volgende dal.", {}}, {}}}},
		{"filmploeg", P::Village, "Licht, camera, wijnhuis",
			"Een filmploeg zoekt 'een huis met een verleden'. Ze betalen goed, maar ze brengen veertig mensen, zes vrachtwagens en een kraan mee.",
			Always, {{M::Reputation, 0, 30}, {M::Level, U(Upgrade::House), 1}}, 7, 200, {
				{"Teken het contract", 0, 0, 1, {"Een week lang mag je je eigen keuken niet in. Er zijn wat rijen platgereden, maar de rekening is ruim betaald.", {{Do::Money, 420}, {Do::Health, -0.12f, 2}, {Do::Weeds, 0.1f, 2}}, "film_premiere", 24}, {}},
				{"Mijn stokken gaan voor", 0, 0, 1, {"De regisseur zucht dramatisch. Dat kan hij goed.", {{Do::Health, 0.02f, 0}}}, {}}}},
		{"oude_klant", P::Village, "De man met de lege fles",
			"Een oude man zet een lege fles op je tafel. Het etiket is van oma. 'Deze dronken we op onze trouwdag,' zegt hij. 'Mijn vrouw is er niet meer. Ik wilde hem nog één keer proeven.'",
			Always, {{M::BottlesInStock, 0, 1}, {M::Day, 0, 16}}, 12, Once, {
				{"Trek een fles open en ga erbij zitten", 0, 1, 1, {"Hij vertelt over haar tot de zon achter de heuvel zakt. Bij het hek draait hij zich om. 'Precies zo smaakte het.' Je vindt later een envelop onder zijn glas.", {{Do::Money, 60}, {Do::Reputation, 3}}}, {}},
				{"Verkoop hem een fles", 0, 1, 1, {"Hij betaalt met gepast geld en draagt de fles met twee handen naar zijn auto.", {{Do::Money, 25}, {Do::Reputation, 1}}}, {}},
				{"Er is helaas niets meer", 0, 0, 1, {"Hij laat de lege fles staan. Je zet hem op de vensterbank.", {}}, {}}}},
		{"bruiloft", P::Colette, "Nog drie dagen tot de bruiloft",
			"Colette belt in paniek. De wijn voor de bruiloft van haar nichtje is van de wagen gerold, zo de rivier in. De eenden zijn erg vrolijk. 'Vierentwintig flessen! Het maakt niet uit welke! Nou ja, een beetje wel!'",
			Growing, {{M::BottlesInStock, 0, 24}}, 13, 50, {
				{"Breng vierentwintig flessen", 0, 24, 1, {"Je komt aan als de eerste gast al dorst heeft. Colette kust je op beide wangen en betaalt dubbel.", {{Do::Money, 380}, {Do::Friendship, 15, Who(P::Colette)}, {Do::Reputation, 3}}}, {}},
				{"Dat gaat nu niet", 0, 0, 1, {"Er wordt getoost met cider. Het nichtje zegt dat het juist wel iets had.", {{Do::Friendship, -5, Who(P::Colette)}}}, {}}}},
		{"opkoper", P::Village, "Een man in een te net pak",
			"'Ik koop partijen,' zegt de man. 'Zesendertig flessen, direct betaald, geen vragen over het etiket.' Hij glimlacht met heel veel tanden.",
			Always, {{M::BottlesInStock, 0, 40}}, 9, 50, {
				{"Verkoop zesendertig flessen", 0, 36, 1, {"Hij telt snel en rijdt nog sneller weg. Je kelder is leger en je beurs voller.", {{Do::Money, 330}}}, {}},
				{"Vraag waar de wijn naartoe gaat", 0, 0, 1, {"Zijn glimlach verdwijnt. Een week later lees je in de krant over valse etiketten. Josiane bedankt je voor de tip.", {{Do::Reputation, 2}, {Do::Friendship, 6, Who(P::Josiane)}}}, {}},
				{"Mijn wijn heeft een naam", 0, 0, 1, {"'Zoals u wilt,' zegt hij, en hij stapt over een plas heen die er niet ligt.", {}}, {}}}},
		{"hond", P::Village, "Een gast met modderpoten",
			"Al drie dagen ligt er een hond voor de schuur. Geen halsband, wel een mening over de kat van Bernard. {domein} bevalt hem blijkbaar.",
			Always, {{M::Day, 0, 7}}, 14, Once, {
				{"Geef hem een mand en een naam: Pépin", 15, 0, 1, {"Hij slaapt de eerste nacht naast de mand en daarna in jouw bed.", {{Do::Friendship, 3, Who(P::Village)}}, "pepin_waakt", 18}, {}},
				{"Zoek zijn baasje", 0, 0, 1, {"Hij blijkt van de bakker in het volgende dorp te zijn. Je krijgt een week lang gratis brood.", {{Do::Friendship, 6, Who(P::Village)}, {Do::Reputation, 1}}}, {}}}},
		{"muntzoeker", P::Village, "Piep, piep, piep",
			"Een man met een koptelefoon en een metaaldetector vraagt of hij over je land mag lopen. 'Hier liep vroeger een Romeinse weg,' zegt hij. 'Wat we vinden, delen we.'",
			Always, {{M::Day, 0, 6}}, 9, Once, {
				{"Laat hem zoeken", 0, 0, 0.55f, {"Zeven spijkers, een hoefijzer en een potje met zilveren munten. Het museum betaalt netjes.", {{Do::Money, 140}, {Do::Reputation, 1}}}, {"Zeven spijkers, een hoefijzer en nog een spijker. Het hoefijzer mag je houden.", {}}},
				{"Laat het verleden rusten", 0, 0, 1, {"Hij piept verder, het dal in.", {}}, {}}}},
		{"belasting", P::Delmas, "Betreft: een vergeten map",
			"Geachte erfgenaam, achter mijn archiefkast lag nog een map van uw grootmoeder. Het betreft een aanslag van negen jaar geleden. Ik schaam mij, zowel voor de map als voor de kast.",
			Always, {{M::Earned, 0, 700}, {M::Day, 0, 30}}, 13, Once, {
				{"Betaal het meteen", 80, 0, 1, {"Delmas stuurt een kwitantie, een excuusbrief en een kwitantie voor de excuusbrief.", {{Do::Friendship, 8, Who(P::Delmas)}, {Do::Reputation, 1}}}, {}},
				{"Laat Delmas bezwaar maken", 0, 0, 0.6f, {"De aanslag is verjaard. Delmas klinkt aan de telefoon bijna uitgelaten.", {{Do::Friendship, 4, Who(P::Delmas)}}}, {"Afgewezen. Er komt ook nog een boete bij.", {{Do::Money, -110}}}},
				{"Leg de map terug achter de kast", 0, 0, 1, {"De belastingdienst vindt hem alsnog. Dat doen ze altijd.", {{Do::Money, -120}, {Do::Friendship, -5, Who(P::Delmas)}}}, {}}}},
		{"kelderwater", P::Fournier, "Natte voeten",
			"Na dagen regen staat er water in de kelder. De onderste kratten drijven al. Madame Fournier staat er tot haar enkels in en wijst alleen maar.",
			Spring | Autumn | Winter, {{M::BottlesInStock, 0, 20}, {M::Day, 0, 18}}, 10, 60, {
				{"Huur een pomp", 40, 0, 1, {"Na een nacht pompen is de vloer schoner dan hij in jaren was.", {{Do::Friendship, 3, Who(P::Fournier)}}}, {}},
				{"Emmers!", 0, 0, 0.5f, {"Vierhonderd emmers later is het droog. Je armen zijn nu langer.", {}}, {"Voor elke emmer eruit komen er twee bij. Een paar kratten zijn niet te redden.", {{Do::Bottles, -8}}}},
				{"Water zakt vanzelf", 0, 0, 1, {"Dat klopt. Maar de etiketten zakken mee.", {{Do::Bottles, -10}}}, {}}}},
		{"sommelier", P::Village, "De stille gast",
			"Aan het einde van de middag zit er iemand alleen op de binnenplaats. Klein notitieboekje, schone schoenen, ruikt aan het glas voordat er iets in zit.",
			Always, {{M::Reputation, 0, 28}, {M::BestQuality, 0, 70}}, 11, 60, {
				{"Schenk je allerbeste wijn", 0, 2, 0.75f, {"Hij schrijft een hele bladzijde vol. De volgende dag komt er een bestelling van een zaak waar je alleen over had gelezen.", {{Do::SpecialOrder, 1.5f}, {Do::Reputation, 3}}}, {"'Interessant,' zegt hij. Dat is geen goed woord.", {{Do::Reputation, -1}}}},
				{"Schenk wat er openstaat", 0, 0, 0.35f, {"Hij glimlacht. 'Eerlijk. Dat proef ik zelden.'", {{Do::Reputation, 4}}}, {"Hij drinkt zijn glas niet leeg.", {{Do::Reputation, -2}}}}}},
		{"japan", P::Village, "Een brief uit Kyoto",
			"Een keurige brief op dik papier. Een klein restaurant in Kyoto heeft over je wijn gelezen en wil hem op de kaart zetten. Ze hebben acht tafels en veel geduld.",
			Always, {{M::Reputation, 0, 50}, {M::BestQuality, 0, 84}}, 12, 80, {
				{"Stuur een proefkist", 0, 3, 1, {"Het antwoord is één zin: 'Wij hebben gezwegen en daarna besteld.'", {{Do::SpecialOrder, 2.f}, {Do::Reputation, 4}}}, {}},
				{"Te ver weg", 0, 0, 1, {"Je bewaart de brief. Het papier is te mooi om weg te gooien.", {}}, {}}}},
		{"kerkuil", P::Lucie, "Ogen in de schuur",
			"Boven de oude pers zitten twee grote ogen in het donker. Een kerkuil, en ze heeft jongen. Lucie fluistert: 'Als je de balk vrij laat, vangt ze elke muis van het domein.'",
			Spring | Summer, {{M::Day, 0, 5}}, 9, Once, {
				{"Laat de balk met rust", 0, 0, 1, {"Je werkt een maand lang op je tenen. Daarna heb je geen muis meer gezien.", {{Do::Health, 0.05f, 0}, {Do::Friendship, 8, Who(P::Lucie)}}}, {}},
				{"Timmer een echte uilenkast", 20, 0, 1, {"Ze trekt er meteen in. De krant plaatst een foto van de uil, met jouw huis onscherp op de achtergrond.", {{Do::Health, 0.05f, 0}, {Do::Friendship, 12, Who(P::Lucie)}, {Do::Reputation, 1}}}, {}},
				{"Jaag haar weg", 0, 0, 1, {"De volgende week zitten er muizen in je jaszak.", {{Do::Friendship, -12, Who(P::Lucie)}, {Do::Health, -0.04f, 4}}}, {}}}},
	};
	return all;
}

// ---------------------------------------------------------------- achievements

static const std::vector<AchievementInfo>& achievements()
{
	static const std::vector<AchievementInfo> all = {
		{"eerste_onkruid", "Groene vingers", "Wied je eerste veld.", {M::WeededPlots, 0, 1}, false},
		{"eerste_oogst", "Paarse handen", "Oogst voor het eerst je eigen druiven.", {M::Harvests, 0, 1}, false},
		{"eerste_fles", "Met jouw jaar erop", "Bottel je eerste wijn.", {M::Bottled, 0, 1}, false},
		{"duizend_flessen", "Een straat vol dozen", "Bottel duizend flessen.", {M::Bottled, 0, 1000}, false},
		{"tienduizend_flessen", "Stoffige kelder", "Bottel tienduizend flessen.", {M::Bottled, 0, 10000}, false},
		{"honderd_verkocht", "Marktkoopman", "Verkoop honderd flessen.", {M::BottlesSold, 0, 100}, false},
		{"vijfduizend_verkocht", "De streek drinkt mee", "Verkoop vijfduizend flessen.", {M::BottlesSold, 0, 5000}, false},
		{"duizend_euro", "Boven de streep", "Heb duizend euro op je rekening.", {M::Money, 0, 1000}, false},
		{"tienduizend_euro", "Oma's spaarpot is te klein", "Heb tienduizend euro op je rekening.", {M::Money, 0, 10000}, false},
		{"ton", "Dikke envelop", "Verdien in totaal honderdduizend euro.", {M::Earned, 0, 100000}, false},
		{"miljoen", "Wijnmiljonair", "Verdien in totaal een miljoen euro.", {M::Earned, 0, 1000000}, false},
		{"eerste_werker", "Niet meer alleen", "Neem iemand in dienst.", {M::Workers, 0, 1}, false},
		{"ploeg", "Een volle eettafel", "Heb acht mensen in dienst.", {M::Workers, 0, 8}, false},
		{"zes_tiles", "Voorbij de muur", "Bezit zes tiles.", {M::Tiles, 0, 6}, false},
		{"twaalf_tiles", "Grootgrondbezitter", "Bezit twaalf tiles.", {M::Tiles, 0, 12}, false},
		{"alles", "Zo ver je kunt kijken", "Bezit het hele dal.", {M::Tiles, 0, GridTiles * GridTiles}, false},
		{"twintig_velden", "Rij na rij", "Heb twintig beplante velden.", {M::Planted, 0, 20}, false},
		{"honderd_velden", "Een zee van blad", "Heb honderd beplante velden.", {M::Planted, 0, 100}, false},
		{"alle_rassen", "Verzamelaar", "Laat alle zeven rassen tegelijk groeien.", {M::Varieties, 0, (float)Variety::Count}, false},
		{"tien_mamie", "Het blijft in de familie", "Heb tien velden met oma's ras.", {M::MamiePlots, 0, 10}, false},
		{"tachtig", "Serieuze wijn", "Maak een wijn van tachtig punten.", {M::BestQuality, 0, 80}, false},
		{"negentig", "Stilte aan tafel", "Maak een wijn van negentig punten.", {M::BestQuality, 0, 90}, false},
		{"zevenennegentig", "Bijna onfatsoenlijk", "Maak een wijn van zevenennegentig punten.", {M::BestQuality, 0, 97}, false},
		{"vat_duizend", "Slapende rijkdom", "Laat duizend liter rijpen op vat.", {M::BarrelLitres, 0, 1000}, false},
		{"bestellingen_tien", "Afspraak is afspraak", "Lever tien bestellingen.", {M::ContractsDone, 0, 10}, false},
		{"bestellingen_vijftig", "De halve streek", "Lever vijftig bestellingen.", {M::ContractsDone, 0, 50}, false},
		{"alle_klanten", "Overal op de kaart", "Lever aan alle twaalf klanten.", {M::ClientsServed, 0, 12}, false},
		{"vaste_klanten", "Huiswijn", "Heb vijf vaste klanten.", {M::LoyalClients, 0, 5}, false},
		{"medaille", "Boven de bar", "Win een medaille op het Concours des Vins.", {M::Medals, 0, 1}, false},
		{"goud", "Het glimt", "Win goud op het Concours des Vins.", {M::Gold, 0, 1}, false},
		{"winnaar", "Bernard zegt niets", "Word eerste op het Concours des Vins.", {M::Wins, 0, 1}, false},
		{"drie_keer", "Een nieuwe traditie", "Word drie keer eerste op het Concours des Vins.", {M::Wins, 0, 3}, false},
		{"huis_af", "De blauwe luiken", "Maak van het wijnhuis een grand domaine.", {M::Level, U(Upgrade::House), 3}, false},
		{"alle_gebouwen", "Geen meter over", "Bouw alle gebouwen.", {M::Buildings, 0, (float)Building::Count}, false},
		{"gasten", "De deur staat open", "Ontvang vijfhonderd bezoekers.", {M::Visitors, 0, 500}, false},
		{"dagboek", "Tussen de regels", "Vind alle bladzijden van oma's dagboek.", {M::DiaryPages, 0, 8}, false},
		{"vijf_jaar", "Je bent van hier", "Begin aan je zesde jaar op het domein.", {M::Year, 0, 6}, false},
		{"verhalen", "Er gebeurt hier altijd wat", "Beantwoord dertig gebeurtenissen.", {M::EventsAnswered, 0, 30}, false},
		{"legende", "Village de Marguerite", "Bereik een reputatie van negentig.", {M::Reputation, 0, 90}, false},
		{"bernard", "Over de muur", "Word goede vrienden met Bernard Lacroix.", {M::Friendship, Who(P::Bernard), 90}, true},
		{"stormen", "Natgeregend", "Doorsta vijf hagelstormen.", {M::StormsSeen, 0, 5}, true},
		{"cuvee", "Cuvée Marguerite", "Maak de wijn die oma altijd wilde maken.", {M::MamieQuality, 0, 90}, true},
	};
	return all;
}
}

const PersonInfo& info(Person p) { return storydata::person(p); }
const std::vector<ChapterInfo>& chapters() { return storydata::chapters(); }
const std::vector<QuestInfo>& quests() { return storydata::quests(); }
const std::vector<LetterInfo>& letters() { return storydata::letters(); }
const std::vector<EventInfo>& events() { return storydata::events(); }
const std::vector<AchievementInfo>& achievements() { return storydata::achievements(); }
const std::vector<ClientInfo>& clients() { return storydata::clients(); }
const std::vector<RivalInfo>& rivals() { return storydata::rivals(); }
}
