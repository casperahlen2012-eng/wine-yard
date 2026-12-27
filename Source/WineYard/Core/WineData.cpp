#include "WineSim.h"
#include <cmath>

namespace wy
{
// ripeDay counts from 1 January: day 240 is 1 September, day 270 is 1 October.
static const VarietyInfo Varieties[] = {
	{"Merlot", true, 25, 80, 8.0f, 4.8f, 257, Soil::Clay, 0.55f, 12, 1, "Zacht en vergevingsgezind. Goed om mee te beginnen."},
	{"Pinot Noir", true, 45, 140, 14.0f, 3.2f, 248, Soil::Limestone, 0.25f, 14, 7, "Dure wijn, maar snel ziek en gevoelig voor vorst."},
	{"Cabernet Sauvignon", true, 45, 135, 11.0f, 4.2f, 272, Soil::Gravel, 0.70f, 20, 5, "Rijpt pas eind september en wordt op vat steeds beter."},
	{"Syrah", true, 40, 120, 10.0f, 4.5f, 264, Soil::Gravel, 0.60f, 15, 9, "Houdt van hitte en kan goed tegen droogte."},
	{"Chardonnay", false, 35, 110, 10.0f, 4.5f, 252, Soil::Limestone, 0.50f, 9, 3, "Witte wijn die met of zonder vat lukt."},
	{"Sauvignon Blanc", false, 30, 95, 8.5f, 5.0f, 245, Soil::Limestone, 0.45f, 3, 2, "Frisse witte wijn. Als eerste rijp, snel te verkopen."},
	{"Vigne de Mamie", true, 0, 60, 13.0f, 3.1f, 259, Soil::Clay, 0.80f, 18, 4, "Oma's vergeten ras. Je kunt het alleen stekken."},
};
static const KindInfo Kinds[] = {
	{"Vrij land", 1, 0, 0, 0, ""},
	{"Oma's wijnhuis", 1, 0, 0, 1, "Klik op het huis om de wijnmakerij binnen te gaan."},
	{"Wijngaard", 1, 90, 0, 0, "Een veld voor wijnstokken. Klik erop om te planten, te verzorgen en te oogsten."},
	{"Marktkraam", 2, 240, 3, 1, "Verkoopt elke week een paar flessen voor een iets hogere prijs."},
	{"Bloemenweide met bijen", 3, 320, 0, 0, "Velden ernaast geven 12% meer druiven."},
	{"Watertoren", 6, 480, 4, 0, "Geeft de velden ernaast vanzelf water."},
	{"Schapenwei", 5, 560, 5, 0, "De schapen houden het onkruid op de velden ernaast kort."},
	{"Personeelshuis", 4, 600, 8, 0, "Woonruimte voor twee werknemers."},
	{"Boomgaard", 7, 420, 0, 0, "Breekt de wind: velden ernaast hebben minder last van vorst en hagel."},
	{"Vatenkelder", 8, 1500, 8, 0, "Ruimte voor acht extra eiken vaten."},
	{"Tractorschuur", 10, 2400, 12, 1, "Hier staat de tractor. Ruimen, ploegen, bemesten en spuiten gaan veel sneller."},
	{"Gisthal", 12, 3200, 14, 0, "Roestvrijstalen tanks: 1.500 liter extra ruimte."},
	{"Proeflokaal", 14, 4500, 25, 1, "Gasten komen proeven en kopen je beste flessen."},
	{"Kwekerij", 16, 3800, 10, 1, "Zaden en stekken kosten de helft en groeien sneller."},
	{"Windmachine", 18, 3000, 9, 0, "Houdt in april de vorst weg van alle velden ernaast."},
	{"Kapel", 20, 6000, 5, 1, "Trekt wandelaars. Je reputatie groeit elke maand een beetje."},
	{"Zonnepanelen", 22, 5200, 0, 1, "Halveert de vaste kosten."},
	{"Château", 25, 18000, 40, 1, "Het pronkstuk van het domein, met gasten die blijven slapen."},
};
static const UpgradeInfo Upgrades[] = {
	{"Gereedschap", 4, {140, 520, 1800, 5200}, {2, 6, 11, 17}, {"Oma's roestige spullen", "Nieuw handgereedschap", "Professionele set", "Elektrisch gereedschap", "Topmateriaal"}, "Al het handwerk gaat sneller."},
	{"Tractor", 3, {900, 5200, 19000}, {10, 15, 23}, {"Oma's tractor doet het niet", "Oude tractor, gerepareerd", "Moderne smalspoortractor", "Zelfrijdende tractor"}, "Hiervoor heb je de tractorschuur nodig."},
	{"Pers", 3, {380, 2300, 8500}, {3, 9, 19}, {"Oma's houten mandpers", "Gerestaureerde mandpers", "Hydraulische pers", "Pneumatische pers"}, "Meer sap uit dezelfde druiven, en sneller."},
	{"Bottelen", 3, {300, 2000, 7800}, {4, 11, 21}, {"Trechter en handkurker", "Halfautomaat", "Bottelmachine", "Volautomatische bottellijn"}, "Flessen vullen, kurken en etiketteren."},
	{"Wijnhuis", 3, {650, 3600, 14000}, {5, 13, 24}, {"Vervallen", "Dak en luiken hersteld", "Gerestaureerd", "Grand domaine"}, "Elke stap maakt het huis mooier en geeft meer reputatie."},
	{"Tanks in huis", 3, {320, 1100, 3000}, {2, 7, 13}, {"Oma's open kuip", "Tweede kuip", "Drie stalen tanks", "Zes stalen tanks"}, "Meer liters tegelijk laten gisten."},
	{"Vaten in huis", 3, {360, 1300, 3400}, {4, 9, 16}, {"Twee oude vaten", "Vier vaten", "Acht vaten", "Zestien vaten"}, "Meer wijn laten rijpen."},
	{"Bedrijfsleider", 1, {2600}, {12}, {"Je regelt alles zelf", "Madame Fournier regelt het"}, "Plant werk vanzelf in. Jij kiest welke klussen automatisch gaan."},
};
static const TaskInfo Tasks[] = {
	{"Ruimen", 9, 0}, {"Ploegen", 7, 0}, {"Planten", 8, 0}, {"Water geven", 4, 0}, {"Bemesten", 4, 5}, {"Wieden", 5, 0},
	{"Snoeien", 7, 0}, {"Spuiten", 4, 4}, {"Oogsten", 9, 0}, {"Rooien", 9, 0}, {"Persen", 9, 0}, {"Bottelen", 9, 0},
};

const VarietyInfo& info(Variety v) { return Varieties[(int)v]; }
const KindInfo& info(Kind k) { return Kinds[(int)k]; }
const UpgradeInfo& info(Upgrade u) { return Upgrades[(int)u]; }
const TaskInfo& info(Task t) { return Tasks[(int)t]; }
const char* name(Soil s) { static const char* n[] = {"Klei", "Kalksteen", "Grind"}; return n[(int)s]; }
const char* name(Weather w) { static const char* n[] = {"Zonnig", "Bewolkt", "Regen", "Storm met hagel", "Nachtvorst", "Hittegolf", "Sneeuw"}; return n[(int)w]; }
const char* name(Stage s) { static const char* n[] = {"Aan het gisten", "Klaar om te persen", "Komt tot rust", "Klaar voor fles of vat", "Rijpt op vat"}; return n[(int)s]; }
const char* monthName(int m)
{
	static const char* n[] = {"januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober", "november", "december"};
	return n[(m % 12 + 12) % 12];
}
const char* Sim::monthAdvice(int m)
{
	static const char* n[] = {
		"De wijngaard slaapt. Snoei de stokken en bottel wijn van vorig jaar.",
		"Laatste rustige maand. Maak het snoeien af.",
		"Snoeien kan nog tot half maart. Vanaf nu kun je planten.",
		"De knoppen lopen uit. Pas op voor nachtvorst.",
		"Alles groeit hard, ook het onkruid. Laatste maand om te planten.",
		"De wijnstokken bloeien. Bijen en droog weer geven meer druiven.",
		"Kleine groene druiven. Geef water als het droog is.",
		"De druiven krijgen kleur. Houd ze gezond.",
		"Oogstmaand! Pluk elk ras als het precies rijp is en begin meteen met wijn maken.",
		"De laatste druiven. In de kelder gist de nieuwe wijn.",
		"De bladeren vallen. Je kunt stekken planten en rode wijn persen.",
		"Winter. Snoeien mag weer, en de wijn rijpt in de kelder."};
	return n[(m % 12 + 12) % 12];
}
}
