#include "WineSim.h"
#include <cmath>

namespace wy
{
static const VarietyInfo Varieties[] = {
	{"Merlot", true, 40, 150, 8.0f, 1.55f, 27, Soil::Clay, 0.55f, 14, "Zacht en vergevingsgezind. Goed om mee te beginnen."},
	{"Pinot Noir", true, 75, 260, 14.0f, 1.05f, 25, Soil::Limestone, 0.25f, 18, "Dure wijn, maar snel ziek en gevoelig voor vorst."},
	{"Cabernet Sauvignon", true, 70, 240, 11.0f, 1.35f, 31, Soil::Gravel, 0.70f, 24, "Rijpt laat en wordt op vat steeds beter."},
	{"Syrah", true, 60, 210, 10.0f, 1.50f, 29, Soil::Gravel, 0.60f, 19, "Houdt van hitte en kan goed tegen droogte."},
	{"Chardonnay", false, 55, 190, 10.0f, 1.50f, 26, Soil::Limestone, 0.50f, 16, "Witte wijn die met of zonder vat lukt."},
	{"Sauvignon Blanc", false, 45, 165, 8.5f, 1.70f, 25, Soil::Limestone, 0.45f, 6, "Frisse witte wijn. Snel klaar en snel te verkopen."},
	{"Vigne de Mamie", true, 0, 0, 13.0f, 0.95f, 28, Soil::Clay, 0.80f, 26, "Oma's vergeten ras. Je kunt het nergens kopen, alleen stekken."},
};
static const BuildingInfo Buildings[] = {
	{"Gisthal", 1800, 3, 42, 29, 9, 6, "Roestvrijstalen tanks: 3.000 liter extra ruimte."},
	{"Vatenkelder", 3400, 4, 88, -28, 8, 7, "Ruimte voor 12 eiken vaten. Rijpen op vat maakt wijn beter."},
	{"Personeelshuis", 2600, 5, 87, 28.5f, 6, 7, "Ruimte voor zes extra werknemers."},
	{"Watertoren", 1100, 2, 10, -33, 3, 3, "Water geven gaat twee keer zo snel en je kunt druppelslangen aanleggen."},
	{"Proeflokaal", 6200, 12, 13, 30, 6, 5, "Toeristen komen proeven en kopen flessen voor een hogere prijs."},
	{"Kwekerij", 2400, 4, 13, 13, 4, 6, "Zaden en stekken kosten de helft en groeien sneller."},
	{"Bijenkasten", 420, 0, 93, 8, 3, 2, "Betere bestuiving: 8% meer druiven."},
	{"Schapen", 680, 2, 93, -8, 4, 4, "Ze lopen tussen de rijen en eten elke dag onkruid."},
	{"Weerstation", 850, 1, 27, -36, 1.5f, 1.5f, "Je ziet het weer vijf dagen vooruit in plaats van twee."},
	{"Vorstkaarsen en hagelnetten", 1700, 3, 27, 36, 2, 2, "Vorst en hagel doen 75% minder schade."},
	{"Zonnepanelen", 3900, 0, 68, 34, 4, 3, "Halveert de dagelijkse vaste kosten."},
};
static const UpgradeInfo Upgrades[] = {
	{"Gereedschap", 4, {260, 900, 2800, 7500}, {"Oma's roestige spullen", "Nieuw handgereedschap", "Professionele set", "Elektrisch gereedschap", "Topmateriaal"}, "Al het handwerk gaat sneller."},
	{"Tractor", 3, {950, 7800, 26000}, {"Oma's tractor doet het niet", "Oude tractor, gerepareerd", "Moderne smalspoortractor", "Zelfrijdende tractor"}, "Ruimen, ploegen, bemesten en spuiten gaan veel sneller."},
	{"Pers", 3, {700, 3600, 12000}, {"Oma's houten mandpers", "Gerestaureerde mandpers", "Hydraulische pers", "Pneumatische pers, automatisch"}, "Meer sap uit dezelfde druiven, en sneller."},
	{"Bottelen", 3, {500, 3200, 11000}, {"Trechter en handkurker", "Halfautomaat", "Bottelmachine", "Volautomatische bottellijn"}, "Flessen vullen, kurken en etiketteren."},
	{"Wijnhuis", 3, {1500, 6500, 22000}, {"Vervallen", "Dak en luiken hersteld", "Gerestaureerd", "Grand domaine"}, "Elke stap maakt het huis mooier en geeft meer reputatie en gasten."},
	{"Extra tanks", 4, {900, 1900, 4200, 9000}, {"Oma's open kuip", "Tweede kuip", "+2.500 liter", "+6.000 liter", "+14.000 liter"}, "Meer liters tegelijk laten gisten."},
	{"Extra vaten", 4, {1300, 2800, 6000, 13000}, {"Twee oude vaten", "+6 vaten", "+14 vaten", "+30 vaten", "+60 vaten"}, "Meer wijn laten rijpen. Hiervoor heb je de vatenkelder nodig."},
	{"Bedrijfsleider", 1, {2200}, {"Je regelt alles zelf", "Madame Fournier regelt het"}, "Plant werk vanzelf in. Jij kiest welke klussen automatisch gaan."},
	{"Irrigatie", 3, {650, 2600, 8500}, {"Met de gieter", "Druppelcomputer", "Sproeiers met vochtsensor", "Slimme irrigatie met voeding"}, "Geeft vanzelf water. Hiervoor heb je de watertoren nodig."},
};
static const TaskInfo Tasks[] = {
	{"Ruimen", 13, 0}, {"Ploegen", 10, 0}, {"Planten", 11, 0}, {"Water geven", 5, 0}, {"Bemesten", 5, 9}, {"Wieden", 7, 0},
	{"Snoeien", 9, 0}, {"Spuiten", 5, 7}, {"Oogsten", 13, 0}, {"Rooien", 14, 0}, {"Persen", 14, 0}, {"Bottelen", 14, 0},
};

const VarietyInfo& info(Variety v) { return Varieties[(int)v]; }
const BuildingInfo& info(Building b) { return Buildings[(int)b]; }
const UpgradeInfo& info(Upgrade u) { return Upgrades[(int)u]; }
const TaskInfo& info(Task t) { return Tasks[(int)t]; }
const char* name(Soil s) { static const char* n[] = {"Klei", "Kalksteen", "Grind"}; return n[(int)s]; }
const char* name(Weather w) { static const char* n[] = {"Zonnig", "Bewolkt", "Regen", "Storm met hagel", "Nachtvorst", "Hittegolf", "Sneeuw"}; return n[(int)w]; }

float terrainHeight(float x, float y)
{
	// Flat around the courtyard, soft waves in the fields.
	float wave = 2.6f * std::sin(x * 0.0125f + 0.6f) * std::cos(y * 0.0105f - 0.4f) + 1.1f * std::sin(x * 0.027f - y * 0.021f);
	float dx = std::fmax(std::fabs(x - 48.f) - 58.f, 0.f), dy = std::fmax(std::fabs(y) - 46.f, 0.f);
	float t = std::fmin(std::sqrt(dx * dx + dy * dy) / 70.f, 1.f);
	return wave * t * t * (3.f - 2.f * t);
}
}
