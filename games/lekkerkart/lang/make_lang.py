"""Lekker Kart text in the 11 official languages. Writes en.txt + <code>.txt (line-aligned) for tools/lang_build.py.
Columns: en | af | nr | xh | zu | nso | st | tn | ss | ve | ts      ("=" keeps the English)
The nine African-language columns are best-effort and should be checked by first-language speakers."""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
CODES = ['af', 'nr', 'xh', 'zu', 'nso', 'st', 'tn', 'ss', 've', 'ts']

ROWS = r"""
Pretoria Jacaranda Lane | Pretoria Jakarandalaan | Indlela yeJacaranda ePitori | Indlela yeJacaranda ePitoli | Umgwaqo weJacaranda ePitoli | Tsela ya Jacaranda Pretoria | Tsela ya Jacaranda Pretoria | Tsela ya Jacaranda Tshwane | Umgwaco weJacaranda ePitoli | Bada ya Jacaranda Pitori | Ndlela ya Jacaranda ePitori
Joburg City Loop | Joburg Stadslus | Ijikelezo ledorobha leJozi | Ujikelezo lwesixeko saseRhawutini | Ukujikeleza kweDolobha laseGoli | Modikologo wa toropo ya Joburg | Potoloho ya toropo ya Joburg | Potologo ya toropo ya Joburg | Kujikeleta kwedolobha laseGoli | Ḓorobo ya Joburg | Doroba ra Joburg
Durban Beachfront | Durban Strandfront | Ilwandle laseThekwini | Unxweme lwaseThekwini | Ugu lolwandle eThekwini | Lebopo la lewatle Durban | Lebopo la lewatle Durban | Lotshitshi lwa lewatle Durban | Lugu lwelwandle eThekwini | Khunzi ya lwanzhe Durban | Ribuwa ra lwandle eThekwini
Soweto Night Ride | Soweto Nagrit | Ukukhwela kwebusuku eSoweto | Ukuqhuba ebusuku eSoweto | Ukushayela ebusuku eSoweto | Go otlela bošego Soweto | Ho kganna bosiu Soweto | Go kgweetsa bosigo Soweto | Kushayela ebusuku eSoweto | U reila vhusiku Soweto | Ku chayela nivusiku eSoweto
Cape Town Coast Road | Kaapstad Kusweg | Umgwaqo wegodu eKapa | Indlela yonxweme eKapa | Umgwaqo wogu eKapa | Tsela ya lebopo Kapa | Tsela ya lebopo Kapa | Tsela ya lotshitshi Kapa | Umgwaco welugu eKapa | Bada ya khunzi Kapa | Gondzo ra ribuwa eKapa
Kruger Safari Trail | Kruger Safaripad | Indlela yesafari eKruger | Umzila wesafari eKruger | Umzila wesafari eKruger | Tsela ya safari Kruger | Tsela ya safari Kruger | Tsela ya safari Kruger | Indlela yesafari eKruger | Nḓila ya safari Kruger | Ndlela ya safari eKruger
Karoo Dust Road | Karoo Grondpad | Umgwaqo wehlabathi eKaroo | Indlela yothuli eKaroo | Umgwaqo wothuli eKaroo | Tsela ya lerole Karoo | Tsela ya lerole Karoo | Tsela ya lerole Karoo | Umgwaco welutfuli eKaroo | Bada ya buḽu Karoo | Gondzo ra ntshuri eKaroo
Drakensberg Pass | Drakensberg-pas | Umgwaqo weentaba zeDrakensberg | Indlela yeentaba eDrakensberg | Umgwaqo wezintaba uKhahlamba | Tsela ya dithaba Drakensberg | Tsela ya dithaba Drakensberg | Tsela ya dithaba Drakensberg | Umgwaco wetintsaba Drakensberg | Bada ya thavha Drakensberg | Ndlela ya tintshava Drakensberg
Biltong Cup | Biltongbeker | Ikomitjhi yeBiltong | Indebe yeBiltong | Indebe yeBiltong | Senwelo sa Biltong | Kopi ya Biltong | Kopi ya Biltong | Indebe yeBiltong | Khaphu ya Biltong | Komichi ya Biltong
Boerewors Cup | Boereworsbeker | Ikomitjhi yeBoerewors | Indebe yeBoerewors | Indebe yeBoerewors | Senwelo sa Boerewors | Kopi ya Boerewors | Kopi ya Boerewors | Indebe yeBoerewors | Khaphu ya Boerewors | Komichi ya Boerewors
Sunday Drive | Sondagrit | Ukukhwela kweSonto | Uhambo lwangeCawa | Ukushayela kwangeSonto | Leeto la Sontaga | Leeto la Sontaha | Loeto la Sontaga | Kushayela kwaSonto | Lwendo lwa Swondaha | Ku chayela ka Sonto
Rush Hour | Spitsuur | Isikhathi sokuphithizela | Ixesha lokuxinana | Isikhathi esiphithizelayo | Nako ya kitimo | Nako ya tshubuhlellano | Nako ya pitlagano | Sikhatsi sekuphitsitela | Tshifhinga tsha khombo | Nkarhi wa ku tsutsuma
Taxi Mode | Taximodus | Indlela yetekisi | Imo yeteksi | Imodi yethekisi | Mokgwa wa thekisi | Mokgwa wa tekesi | Mokgwa wa thekisi | Indlela yelitekisi | Nḓila ya thekisi | Ndlela ya xitekisi
Easy and relaxed | Maklik en ontspanne | Kulula begodu kuphumulile | Kulula kwaye kuthe cwaka | Kulula futhi kuphumulile | Go bonolo le go iketla | Ho bonolo le ho iketla | Go motlhofo e bile go iketlile | Kulula futsi kuphumulile | Zwi a leluwa nahone zwo ḓifha | Swi olova naswona swi rhula
Faster karts, sharper rivals | Vinniger karts, slimmer teenstanders | Amakharti arhabako, iimbangi ezihlakaniphileko | Iikharti ezikhawulezayo, iimbangi ezibukhali | Amakhathi ashesha, izimbangi ezibukhali | Dikara tša lebelo, baphenkgišani ba bohlale | Dikara tse lebelo, bahanyetsi ba bohlale | Dikara tse di bonako, baganetsi ba ba botlhale | Tikhathi letishesha, timbangi letibukhali | Dzikara dza u ṱavhanya, vhaṱaṱisani vha vhuṱali | Tikara to hatlisa, vaphikizani vo tlhariha
Full speed, no mercy! | Volspoed, geen genade nie! | Ngejubane elipheleleko, akunasihawu! | Ngesantya esipheleleyo, akukho nceba! | Ngejubane eligcwele, akukho sihawu! | Ka lebelo ka moka, ga go kgaugelo! | Ka lebelo lohle, ha ho mohau! | Ka lobelo lotlhe, ga go kutlwelobotlhoko! | Ngelijubane lonkhe, kute sihawu! | Nga u ṱavhanya hoṱhe, a hu na khathutshelo! | Hi rivilo hinkwaro, a ku na tintswalo!
Bakkie | = | Ibhakgi | Ibhakkie | Ibhakkie | = | = | = | Libhakhi | = | =
Motorbike | Motorfiets | Isithuthuthu | Isithuthuthu | Isithuthuthu | Sethuthuthu | Sethuthuthu | Sethuthuthu | Sitfututfu | Tshithuthuthu | Xithuthuthu
Taxi | = | Itekisi | Iteksi | Ithekisi | Thekisi | Tekesi | Thekisi | Litekisi | Thekisi | Xitekisi
Hatchback | Luikrug | = | = | = | = | = | = | = | = | =
Spinner | = | = | = | = | = | = | = | = | = | =
Tractor | Trekker | Itrekere | Itrektara | Ugandaganda | Terekere | Terekere | Terekere | Lugandaganda | Thirekhitha | Xitirekere
Scooter | Bromponie | Isikuta | Isikuta | Isikuta | Sekuta | Sekuta | Sekuta | Sikuta | Tshikuta | Xikuta
Tuk-tuk | = | = | = | = | = | = | = | = | = | =
Biltong Boost | Biltong-hupstoot | Amandla weBiltong | Amandla eBiltong | Amandla eBiltong | Maatla a Biltong | Matla a Biltong | Maatla a Biltong | Emandla eBiltong | Maanḓa a Biltong | Matimba ya Biltong
Triple Biltong | Driedubbel Biltong | IBiltong kathathu | IBiltong kathathu | IBiltong kathathu | Biltong ga tharo | Biltong ha tharo | Biltong gararo | Biltong kantsatfu | Biltong luraru | Biltong kanharhu
Mielie | = | Umbila | Umbona | Umbila | Lefela | Poone | Mmidi | Umbila | Mavhele | Xifake
Triple Mielie | Driedubbel Mielie | Umbila kathathu | Umbona kathathu | Umbila kathathu | Lefela ga tharo | Poone ha tharo | Mmidi gararo | Umbila kantsatfu | Mavhele luraru | Xifake kanharhu
Hadeda | = | = | Ing'ang'ane | INkankane | = | = | = | = | = | =
Pothole | Slaggat | Umgodi | Umngxuma | Umgodi | Molete | Lesoba | Mosima | Umgodzi | Gomba | Mugodi
Vuvuzela | = | = | = | = | = | = | = | = | = | =
Protea Shield | Protea-skild | Isihlangu seProtea | Ikhaka leProtea | Isihlangu seProtea | Kotse ya Protea | Thebe ya Protea | Thebe ya Protea | Lihawu leProtea | Tshiṱangu tsha Protea | Xitlhangu xa Protea
Baboon | Bobbejaan | Imfene | Imfene | Imfene | Tšhwene | Tshwene | Tshwene | Imfene | Pfene | Mfenhe
Load Shedding | Beurtkrag | Ukucinywa kwegezi | Ukucinywa kombane | Ukucishwa kukagesi | Go tima mohlagase | Ho tima motlakase | Go tima motlakase | Kucinywa kwagesi | U dzima mudagasi | Ku tima gezi
Cheetah Sprint | Jagluiperd-naelloop | Ukugijima kwengulule | Ukubaleka kwehlosi | Ukugijima kwengulule | Lebelo la lengau | Lebelo la lengau | Lobelo la lengau | Kugijima kwengulule | U gidima ha dabadaba | Ku tsutsuma ka ndloti
Speed | Spoed | Ijubane | Isantya | Ijubane | Lebelo | Lebelo | Lobelo | Lijubane | Ṱavhanyo | Rivilo
Acceleration | Versnelling | Ukurhabisa | Ukukhawulezisa | Ukusheshisa | Go akgofiša | Ho potlakisa | Go akofisa | Kushesha | U ṱavhanyisa | Ku hatlisa
Weight | Gewig | Ubudisi | Ubunzima | Isisindo | Boima | Boima | Bokete | Sisindvo | Vhuleme | Ntiko
Handling | Hantering | Ukuphatha | Ukulawula | Ukuphatha | Taolo | Taolo | Taolo | Kuphatsa | Vhulangi | Vulawuri
Off-road | Veldry | Ngaphandle kwendlela | Ngaphandle kwendlela | Ngaphandle komgwaqo | Ka ntle ga tsela | Kantle ho tsela | Kwa ntle ga tsela | Ngaphandle kwemgwaco | Nnḓa ha bada | Ehandle ka gondzo
LAP | RONDTE | IJIKO | UJIKELEZO | UMJIKELEZO | MODIKO | POTOLOHO | POTOLOGO | LIJIKO | MUDZULUWO | RHENDZELEKO
GO! | RY! | KHAMBA! | HAMBA! | HAMBA! | SEPELA! | TSAMAYA! | TSAMAYA! | HAMBA! | TUWANI! | FAMBA!
LOAD SHEDDING! | BEURTKRAG! | UKUCINYWA KWEGEZI! | UMBANE UCIMILE! | UGESI UCIMILE! | MOHLAGASE O TIMILE! | MOTLAKASE O TIMILE! | MOTLAKASE O TIMILE! | GESI UCIMILE! | MUDAGASI WO DZIMA! | GEZI RI TIMILE!
FINISH! | KLAAR! | KUPHELILE! | KUGQITYIWE! | KUPHELILE! | MAFELELO! | QETELLO! | BOFELO! | KUPHELILE! | MAGUMO! | MAHETELELO!
OK | = | = | = | = | = | = | = | = | = | =
FINAL LAP! | LAASTE RONDTE! | IJIKO LOKUGCINA! | UJIKELEZO LOKUGQIBELA! | UMJIKELEZO WOKUGCINA! | MODIKO WA MAFELELO! | POTOLOHO YA HO QETELA! | POTOLOGO YA BOFELO! | LIJIKO LEKUGCINA! | MUDZULUWO WA U FHEDZISA! | RHENDZELEKO RO HETELELA!
START: pause | START: pouse | START: misa | START: nqumama | START: misa | START: emiša | START: emisa | START: emisa | START: misa | START: imisa | START: yimisa
Continue | Gaan voort | Ragela phambili | Qhubeka | Qhubeka | Tšwela pele | Tswela pele | Tswelela | Chubeka | Bvelaphanḓa | Yisa emahlweni
Restart race | Herbegin wedren | Thoma umjaho kabutjha | Qala ugqatso kwakhona | Qala umjaho kabusha | Thoma lebelo gape | Qala peiso hape | Simolola lobelo gape | Cala umjaho kabusha | Thoma mutambo hafhu | Sungula mphikizano nakambe
Quit | Verlaat | Phuma | Phuma | Phuma | Tšwa | Tswa | Tswa | Phuma | Bvani | Huma
PAUSED | GEPOUSEER | KUMISIWE | KUMISIWE | KUMISIWE | E EMIŠITŠWE | E EMISITSWE | E EMISITSWE | KUMISIWE | ZWO IMISWA | YIMISIWILE
Rocket start! Lekker! | Vuurpylwegspring! Lekker! | Ukuthoma kwerokhethi! Lekker! | Ukuqala okunjengerokethi! Lekker! | Ukuqala kwerokhethi! Lekker! | Go thoma ga rokete! Lekker! | Qalo ya rokete! Lekker! | Tshimologo ya rokete! Lekker! | Kucala kwerokhethi! Lekker! | U thoma ha rokhethe! Lekker! | Ku sungula ka rokete! Lekker!
Stalled! Eish! | Gestaak! Eish! | Kumile! Eish! | Imile! Eish! | Kumile! Eish! | E emile! Eish! | E emile! Eish! | E emile! Eish! | Kumile! Eish! | Yo ima! Eish! | Yi yimile! Eish!
WRONG WAY! | VERKEERDE KANT! | INDLELA ENGASILO! | INDLELA ENGALUNGANGA! | INDLELA ENGALUNGILE! | TSELA E FOŠAGANEGO! | TSELA E FOSAHETSENG! | TSELA E E PHOSAGETSENG! | INDLELA LENGASIYO! | NḒILA I SI YONE! | NDLELA LEYI HOXEKE!
Splash! Swim, bru! | Plons! Swem, bru! | Plontsi! Ntjhuma, bru! | Plontsi! Qubha, bru! | Plontsi! Bhukuda, bru! | Phlatšhi! Rutha, bru! | Phatshi! Sesa, bru! | Phatshi! Thuma, bru! | Plontsi! Bhukuda, bru! | Phatsha! Bambelani, bru! | Phatsa! Hlambela, bru!
Eina! Pothole! | Eina! Slaggat! | Eina! Umgodi! | Eina! Umngxuma! | Eina! Umgodi! | Eina! Molete! | Eina! Lesoba! | Eina! Mosima! | Eina! Umgodzi! | Eina! Gomba! | Eina! Mugodi!
HA-HA-HADEDA! | = | = | = | = | = | = | = | = | = | =
Mielie'd! | Gemielie! | Umbila! | Umbona! | Umbila! | Lefela! | Poone! | Mmidi! | Umbila! | Mavhele! | Xifake!
Taxi! Watch out! | Taxi! Pasop! | Itekisi! Qaphela! | Iteksi! Lumka! | Ithekisi! Qaphela! | Thekisi! Hlokomela! | Tekesi! Hlokomela! | Thekisi! Tlhokomela! | Litekisi! Caphela! | Thekisi! Ṱhogomelani! | Xitekisi! Tivonele!
Eish! Animals crossing! | Eish! Diere steek oor! | Eish! Iinlwana ziyaqabula! | Eish! Izilwanyana ziyawela! | Eish! Izilwane ziyawela! | Eish! Diphoofolo di a tshela! | Eish! Diphoofolo di a tshela! | Eish! Diphologolo di a kgabaganya! | Eish! Tilwane tiyawela! | Eish! Zwipuka zwi a pfuka! | Eish! Swiharhi swa tsemakanya!
A baboon stole your item! | 'n Bobbejaan het jou item gesteel! | Imfene yebe into yakho! | Imfene ibe into yakho! | Imfene intshontshe into yakho! | Tšhwene e utswitše selo sa gago! | Tshwene e utswitse ntho ya hao! | Tshwene e utswile selo sa gago! | Imfene yebe intfo yakho! | Pfene yo tswa tshithu tshaṋu! | Mfenhe yi yive nchumu wa wena!
Baboon got: %s | Bobbejaan kry: %s | Imfene ifumene: %s | Imfene ifumene: %s | Imfene ithole: %s | Tšhwene e hweditše: %s | Tshwene e fumane: %s | Tshwene e bone: %s | Imfene itfole: %s | Pfene yo wana: %s | Mfenhe yi kumile: %s
Loading... | Laai tans... | Iyalayitha... | Iyalayisha... | Iyalayisha... | E a laiša... | E a kenya... | E a tsenya... | Iyalayisha... | Zwi khou hwala... | Swa layicha...
A: choose   B: back | A: kies   B: terug | A: khetha   B: emva | A: khetha   B: buya | A: khetha   B: emuva | A: kgetha   B: morago | A: kgetha   B: morao | A: tlhopha   B: morago | A: khetsa   B: emuva | A: nanga   B: murahu | A: hlawula   B: endzhaku
Choose your driver | Kies jou bestuurder | Khetha umtjhayeli wakho | Khetha umqhubi wakho | Khetha umshayeli wakho | Kgetha mootledi wa gago | Kgetha mokganni wa hao | Tlhopha mokgweetsi wa gago | Khetsa umshayeli wakho | Nangani mureili waṋu | Hlawula muchayeri wa wena
Choose a track | Kies 'n baan | Khetha indlela | Khetha umzila | Khetha umzila | Kgetha tsela | Kgetha tsela | Tlhopha tsela | Khetsa umgwaco | Nangani bada | Hlawula ndlela
Best time | Beste tyd | Isikhathi esihle | Elona xesha lihle | Isikhathi esihle | Nako ye kaone | Nako e ntle | Nako e e botoka | Sikhatsi lesihle | Tshifhinga tsha khwine | Nkarhi wo antswa
Best lap | Beste rondte | Ijiko elihle | Owona ujikelezo | Umjikelezo omuhle | Modiko wo mokaone | Potoloho e ntle | Potologo e e botoka | Lijiko lelihle | Mudzuluwo wa khwine | Rhendzeleko ro antswa
Grand Prix | = | = | = | = | = | = | = | = | = | =
Time Trial | Tydtoets | Ilingo lesikhathi | Uvavanyo lwexesha | Ukuhlolwa kwesikhathi | Teko ya nako | Teko ya nako | Teko ya nako | Kuhlolwa kwesikhatsi | Ndingo ya tshifhinga | Ndzingo wa nkarhi
Free Race | Vrye wedren | Umjaho okhululekileko | Ugqatso olukhululekileyo | Umjaho okhululekile | Lebelo la go lokologa | Peiso e lokolohileng | Lobelo lo lo gololesegileng | Umjaho lokhululekile | Mutambo wo vhofholowaho | Mphikizano wo ntshunxeka
How to Play | Hoe om te speel | Indlela yokudlala | Indlela yokudlala | Indlela yokudlala | Tsela ya go bapala | Mokgwa wa ho bapala | Tsela ya go tshameka | Indlela yekudlala | Nḓila ya u tamba | Ndlela yo tlanga
Records | Rekords | Amarekhodi | Iirekhodi | Amarekhodi | Direkhoto | Direkoto | Direkoto | Emarekhodi | Rekhodo | Tirhekhodo
Choose a cup | Kies 'n beker | Khetha ikomitjhi | Khetha indebe | Khetha indebe | Kgetha senwelo | Kgetha kopi | Tlhopha kopi | Khetsa indebe | Nangani khaphu | Hlawula komichi
Race again | Jaag weer | Jaha godu | Gqatsa kwakhona | Jaha futhi | Kitima gape | Matha hape | Taboga gape | Jaha futsi | Gidimani hafhu | Tsutsuma nakambe
Main menu | Hoofkieslys | Imenyu enqophileko | Imenyu ephambili | Imenyu enkulu | Lelokelelo le legolo | Lenane le leholo | Lenaane le legolo | Imenyu lenkhulu | Mezhu khulwane | Menyu leyikulu
Next track | Volgende baan | Indlela elandelako | Umzila olandelayo | Umzila olandelayo | Tsela ye e latelago | Tsela e latelang | Tsela e e latelang | Umgwaco lolandzelako | Bada i tevhelaho | Ndlela leyi landzelaka
NEW RECORD! | NUWE REKORD! | IREKHODI ELITHA! | IREKHODI ENTSHA! | IREKHODI ELISHA! | REKHOTO YE MPSHA! | REKOTO E NTJHA! | REKOTO E NTŠHA! | LIREKHODI LELISHA! | REKHODO NTSWA! | RHEKHODO LERINTSHWA!
TIME TRIAL | TYDTOETS | ILINGO LESIKHATHI | UVAVANYO LWEXESHA | UKUHLOLWA KWESIKHATHI | TEKO YA NAKO | TEKO YA NAKO | TEKO YA NAKO | KUHLOLWA KWESIKHATSI | NDINGO YA TSHIFHINGA | NDZINGO WA NKARHI
Time | Tyd | Isikhathi | Ixesha | Isikhathi | Nako | Nako | Nako | Sikhatsi | Tshifhinga | Nkarhi
Race %d of 4 | Wedren %d van 4 | Umjaho %d ku-4 | Ugqatso %d kwezi-4 | Umjaho %d kwezi-4 | Lebelo %d go 4 | Peiso %d ho 4 | Lobelo %d mo go 4 | Umjaho %d kuta-4 | Mutambo %d kha 4 | Mphikizano %d eka 4
Lekker! You won! | Lekker! Jy het gewen! | Lekker! Uthumile! | Lekker! Uphumelele! | Lekker! Unqobile! | Lekker! O fentše! | Lekker! O hapile! | Lekker! O fentse! | Lekker! Unqobile! | Lekker! No kunda! | Lekker! U hlurile!
Great drive! | Wonderlike rit! | Ukutjhayela okuhle! | Uqhubo oluhle! | Ukushayela okuhle! | Go otlela go gobotse! | Ho kganna ho hotle! | Go kgweetsa go go siameng! | Kushayela lokuhle! | U reila hu naka! | Ku chayela lokunene!
On the podium! | Op die podium! | Esiteji sabathumi! | Kwiqonga! | Esiteji sabanqobi! | Sefaleng! | Sethaleng! | Mo seraleng! | Esiteji! | Kha tshiṱeidzhi! | Eka xitejini!
Keep trying, bru! | Hou aan probeer, bru! | Ragela phambili ulinga, bru! | Qhubeka uzama, bru! | Qhubeka uzama, bru! | Tšwela pele o leka, bru! | Tswela pele o leka, bru! | Tswelela o leka, bru! | Chubeka uzama, bru! | Bvelaphanḓa ni tshi lingedza, bru! | Yisa emahlweni u ringeta, bru!
Standings | Puntelys | Amaphuzu | Iindawo | Ukuma kwamaphuzu | Maemo | Maemo | Maemo | Kuma kwemaphuzu | Vhuimo | Swiyimo
Champion! Gold trophy! | Kampioen! Goue trofee! | Umpetha! Ikomitjhi yegolide! | Intshatsheli! Indebe yegolide! | Umpetha! Indebe yegolide! | Mmampodi! Senwelo sa gauta! | Mpheti! Kopi ya kgauta! | Mmampodi! Kopi ya gauta! | Mphetsa! Indebe yegolide! | Mukundi! Khaphu ya musuku! | Nhenha! Komichi ya nsuku!
Silver trophy! | Silwer trofee! | Ikomitjhi yesiliva! | Indebe yesilivere! | Indebe yesiliva! | Senwelo sa silibera! | Kopi ya silefera! | Kopi ya selefera! | Indebe yesiliva! | Khaphu ya silivere! | Komichi ya silivhere!
Bronze trophy! | Brons trofee! | Ikomitjhi yethusi! | Indebe yobhedu! | Indebe yethusi! | Senwelo sa koporo! | Kopi ya koporo! | Kopi ya kgotlho! | Indebe yelitfusi! | Khaphu ya vhuronzi! | Komichi ya koporo!
No trophy this time | Geen trofee hierdie keer nie | Akunakomitjhi kwanje | Akukho ndebe ngeli xesha | Ayikho indebe kulokhu | Ga go senwelo lekgetlong le | Ha ho kopi lekgetlong lena | Ga go kopi lekgetlong leno | Kute indebe kulesikhatsi | A hu na khaphu zwino | A ku na komichi sweswi
Points: %d | Punte: %d | Amaphuzu: %d | Amanqaku: %d | Amaphuzu: %d | Dintlha: %d | Dintlha: %d | Dintlha: %d | Emaphuzu: %d | Zwikoro: %d | Tinhlayo: %d
Trophies | Trofeë | Iinkomitjhi | Iindebe | Izindebe | Dinwelo | Dikopi | Dikopi | Tindebe | Khaphu | Tikomichi
Best times | Beste tye | Iinkhathi ezihle | Awona maxesha | Izikhathi ezihle | Dinako tše kaone | Dinako tse ntle | Dinako tse di botoka | Tikhatsi letinhle | Zwifhinga zwa khwine | Minkarhi yo antswa
Proudly South African | Trots Suid-Afrikaans | Ngokuziqhenya ngeSewula Afrika | Ngokuzingca ngoMzantsi Afrika | Ngokuziqhenya ngeNingizimu Afrika | Ka boikgantšho bja Afrika Borwa | Ka boikgantsho ba Afrika Borwa | Ka boikgantsho jwa Aforika Borwa | Ngekutigcabha ngeNingizimu Afrika | Nga u ḓiseisa nga Afurika Tshipembe | Hi ku tinyungubyisa hi Afrika-Dzonga
3 laps. Be first! | 3 rondtes. Wees eerste! | Amajiko ama-3. Iba ngowokuthoma! | Ujikelezo lwe-3. Yiba ngowokuqala! | Imijikelezo emi-3. Yiba ngowokuqala! | Modiko e 3. Eba wa pele! | Dipotoloho tse 3. Eba wa pele! | Dipotologo di le 3. Nna wa ntlha! | Emajiko la-3. Ba ngewekucala! | Midzuluwo ya 3. Vhani wa u thoma! | Swirhendzeleko swa 3. Va wo sungula!
Blue sparks... | Blou vonke... | Iinhlasi ezihlaza... | Iintlantsi eziluhlaza... | Izinhlansi eziluhlaza... | Ditlhase tše tala... | Ditlhase tse putswa... | Ditlhase tse di tala... | Tinhlansi letiluhlata... | Ṱhase dza buḽu... | Swihatsi swa wasi...
Orange sparks! | Oranje vonke! | Iinhlasi ezisawolintjhi! | Iintlantsi eziorenji! | Izinhlansi ezisawolintshi! | Ditlhase tša namune! | Ditlhase tsa lamunu! | Ditlhase tsa namune! | Tinhlansi letisawolintji! | Ṱhase dza namune! | Swihatsi swa lamula!
Lekker boxes | Lekker-bokse | Amabhokisi weLekker | Iibhokisi zeLekker | Amabhokisi eLekker | Mapokisi a Lekker | Mabokose a Lekker | Mabokoso a Lekker | Emabhokisi eLekker | Mabogisi a Lekker | Mabokisi ya Lekker
Proudly South African items | Trots Suid-Afrikaanse items | Izinto zeSewula Afrika | Izinto zoMzantsi Afrika | Izinto zaseNingizimu Afrika | Dilo tša Afrika Borwa | Dintho tsa Afrika Borwa | Dilo tsa Aforika Borwa | Tintfo taseNingizimu Afrika | Zwithu zwa Afurika Tshipembe | Swilo swa Afrika-Dzonga
Potholes! | Slaggate! | Imigodi! | Imingxuma! | Imigodi! | Melete! | Masoba! | Mesima! | Imigodzi! | Magomba! | Migodi!
Animals crossing | Diere steek oor | Iinlwana ziyaqabula | Izilwanyana ziyawela | Izilwane ziyawela | Diphoofolo di a tshela | Diphoofolo di a tshela | Diphologolo di a kgabaganya | Tilwane tiyawela | Zwipuka zwi a pfuka | Swiharhi swa tsemakanya
10 8 6 5 4 3 2 1 points | 10 8 6 5 4 3 2 1 punte | 10 8 6 5 4 3 2 1 amaphuzu | 10 8 6 5 4 3 2 1 amanqaku | 10 8 6 5 4 3 2 1 amaphuzu | 10 8 6 5 4 3 2 1 dintlha | 10 8 6 5 4 3 2 1 dintlha | 10 8 6 5 4 3 2 1 dintlha | 10 8 6 5 4 3 2 1 emaphuzu | 10 8 6 5 4 3 2 1 zwikoro | 10 8 6 5 4 3 2 1 tinhlayo
gas | petrol | igesi | irhasi | uphethiloli | peterole | peterole | peterole | liphetroli | phethiroḽo | petirolo
brake | rem | ibhreki | ibhuleki | ibhuleki | poreki | bereki | boreki | libhuleki | bureki | buriki
steer | stuur | jikisa | jika | jika | sokologa | kganna | kgweetsa | jika | reila | chayela
A = gas, B = brake | A = petrol, B = rem | A = igesi, B = ibhreki | A = irhasi, B = ibhuleki | A = uphethiloli, B = ibhuleki | A = peterole, B = poreki | A = peterole, B = bereki | A = peterole, B = boreki | A = liphetroli, B = libhuleki | A = phethiroḽo, B = bureki | A = petirolo, B = buriki
D-pad left/right to steer | D-pad links/regs om te stuur | D-pad kesancele/kesudla ukujika | D-pad ekhohlo/ekunene ukujika | D-pad kwesokunxele/kwesokudla ukujika | D-pad nngele/ngele go sokologa | D-pad letshehadi/letona ho kganna | D-pad molema/moja go kgweetsa | D-pad ngesencele/ngesekudla kujika | D-pad monde wa ulia/wa u ḽa u reila | D-pad ximatsi/xinene ku chayela
Hold R and steer to drift | Hou R en stuur om te gly | Bamba u-R ujike bona utjhelele | Bamba u-R ujike ukuze utyibilike | Bamba u-R ujike ukuze ushelele | Swara R o sokologe go thelela | Tshwara R o kganne ho thella | Tshwara R o kgweetse go relela | Bamba R ujike kuze ushelele | Farani R ni reile u shelela | Khoma R u chayela ku rhetela
Let go on orange sparks = BOOST | Los op oranje vonke = HUPSTOOT | Yeka eenhlasini ezisawolintjhi = AMANDLA | Yekela kwiintlantsi eziorenji = AMANDLA | Yekela ezinhlansini ezisawolintshi = AMANDLA | Tlogela ka ditlhase tša namune = MAATLA | Tlohela ka ditlhase tsa lamunu = MATLA | Tlogela ka ditlhase tsa namune = MAATLA | Yekela etinhlansini letisawolintji = EMANDLA | Litshani kha ṱhase dza namune = MAANḒA | Tshika eka swihatsi swa lamula = MATIMBA
Drive through boxes for items | Ry deur bokse vir items | Tjhayela ngamabhokisi ufumane izinto | Qhuba kwiibhokisi ufumane izinto | Shayela emabhokisini uthole izinto | Otlela ka mapokisi o hwetše dilo | Kganna ka mabokose o fumane dintho | Kgweetsa ka mabokoso o bone dilo | Shayela ngemabhokisi utfole tintfo | Reilani nga mabogisi ni wane zwithu | Chayela hi le mabokisini u kuma swilo
L or X to use. Hold DOWN to throw back | L of X om te gebruik. Hou AF om terug te gooi | L namkha X ukusebenzisa. Bamba PHASI ujikijele emuva | L okanye X ukusebenzisa. Bamba EZANTSI ujule ngasemva | L noma X ukusebenzisa. Bamba PHANSI ujikijele emuva | L goba X go šomiša. Swara FASE go lahlela morago | L kapa X ho sebedisa. Tshwara TLASE ho lahlela morao | L kgotsa X go dirisa. Tshwara TLASE go latlhela morago | L nome X kusebentisa. Bamba PHANSI ujikijele emuva | L kana X u shumisa. Farani FHASI u posela murahu | L kumbe X ku tirhisa. Khoma EHANSI u hoxa endzhaku
Behind? You get better items! | Agter? Jy kry beter items! | Ungemva? Uthola izinto ezingcono! | Ungasemva? Ufumana izinto ezingcono! | Ungemuva? Uthola izinto ezingcono! | O ka morago? O hwetša dilo tše kaone! | O ka morao? O fumana dintho tse betere! | O kwa morago? O bona dilo tse di botoka! | Usemuva? Utfola tintfo letincono! | Ni murahu? Ni wana zwithu zwa khwine! | U le ndzhaku? U kuma swilo swo antswa!
Cheetah Sprint drives for you | Jagluiperd-naelloop bestuur vir jou | Ukugijima kwengulule kukutjhayelela | Ukubaleka kwehlosi kukuqhubela | Ukugijima kwengulule kuyakushayelela | Lebelo la lengau le go otlela | Lebelo la lengau le o kgannela | Lobelo la lengau le go kgweetsetsa | Kugijima kwengulule kuyakushayelela | U gidima ha dabadaba hu ni reilela | Ku tsutsuma ka ndloti ku ku chayelela
Potholes, walls and animals slow you | Slaggate, mure en diere vertraag jou | Imigodi, iintangu neenlwana zikwehlisa | Imingxuma, iindonga nezilwanyana zikucothisa | Imigodi, izindonga nezilwane zikwehlisa | Melete, maboto le diphoofolo di go diegiša | Masoba, mabota le diphoofolo di o diehisa | Mesima, dipota le diphologolo di go diegisa | Imigodzi, tindonga netilwane tikwehlisa | Magomba, mibumbano na zwipuka zwi ni ongolisa | Migodi, marhangu ni swiharhi swi ku nonokisa
Load shedding = drive in the dark! | Beurtkrag = ry in die donker! | Ukucinywa kwegezi = tjhayela ebumnyameni! | Ukucinywa kombane = qhuba ebumnyameni! | Ukucishwa kukagesi = shayela ebumnyameni! | Go tima mohlagase = otlela leswiswing! | Ho tima motlakase = kganna lefifing! | Go tima motlakase = kgweetsa mo lefifing! | Kucinywa kwagesi = shayela ebumnyameni! | U dzima mudagasi = reilani swiswini! | Ku tima gezi = chayela emunyameni!
4 races in a cup. Most points wins | 4 wedrenne per beker. Meeste punte wen | Imijaho emi-4 ekomitjhini. Amaphuzu amanengi ayathumba | Iigqatso ezi-4 kwindebe. Awona manqaku maninzi ayaphumelela | Imijaho emi-4 endebeni. Amaphuzu amaningi ayanqoba | Mabelo a 4 senwelong. Dintlha tše dintši di a fenya | Dipeiso tse 4 kopong. Dintlha tse ngata di a hlola | Dilobelo di le 4 mo kopong. Dintlha tse dintsi di a fenya | Imijaho le-4 endebeni. Emaphuzu lamanyenti ayanqoba | Mitambo ya 4 kha khaphu. Zwikoro zwinzhi zwi a kunda | Mimphikizano ya 4 eka komichi. Tinhlayo to tala ti hlula
Top 3 = trophy. Lekker! | Top 3 = trofee. Lekker! | Aba-3 bokuthoma = ikomitjhi. Lekker! | Aba-3 bokuqala = indebe. Lekker! | Aba-3 bokuqala = indebe. Lekker! | Ba 3 ba pele = senwelo. Lekker! | Ba 3 ba pele = kopi. Lekker! | Ba 3 ba ntlha = kopi. Lekker! | Labo-3 bekucala = indebe. Lekker! | Vha 3 vha u thoma = khaphu. Lekker! | Va 3 vo sungula = komichi. Lekker!
"""

# column order in ROWS: en, af, nr, xh, zu, nso, st, tn, ss, ve, ts
ORDER = ['en', 'af', 'nr', 'xh', 'zu', 'nso', 'st', 'tn', 'ss', 've', 'ts']


def main():
    rows = [r for r in ROWS.strip().split('\n') if r.strip()]
    cols = {c: [] for c in ORDER}
    for n, r in enumerate(rows, 1):
        f = [x.strip() for x in r.split(' | ')]
        assert len(f) == 11, (n, len(f), r[:60])
        for c, v in zip(ORDER, f):
            cols[c].append(v)
    for c in ORDER:
        with open(os.path.join(HERE, c + '.txt'), 'w', encoding='utf-8', newline='\n') as fh:
            fh.write('\n'.join(cols[c]) + '\n')
    print(len(rows), 'lines x 11 languages')


if __name__ == '__main__':
    main()
