"""Befehlswörter für correct.fix_verb: „oiga o aquecimento“ → „liga o aquecimento“.

VERBS: je Zeile ein Befehl mit seinen Formen. Verriegeln und Entriegeln fehlt mit Absicht.
NOUNS: wovon die Rede sein muss, wenn weder Gerät noch Bereich genannt wird.
REAL: echte Wörter, die einem Befehl ähneln und so gemeint sein können – nie ändern.
"""

VERBS: dict[str, tuple[str, ...]] = {
    "de": ("schalte schalt", "mache", "öffne", "schließe schließ", "stelle stell", "setze", "dimme", "starte", "stoppe", "aktiviere", "deaktiviere", "erhöhe", "verringere"),
    "en": ("turn", "switch", "open", "close", "raise", "lower", "start", "stop", "activate", "deactivate", "increase", "decrease"),
    "pt": ("liga ligue", "desliga desligue", "acende acenda", "apaga apague", "abre abra", "fecha feche", "aumenta aumente", "diminui diminua", "baixa baixe", "sobe suba", "coloca coloque", "define defina", "muda mude", "ativa ative", "desativa desative"),
    "es": ("enciende encienda", "apaga apague", "abre abra", "cierra cierre", "sube suba", "baja baje", "activa active", "desactiva desactive", "aumenta aumente", "reduce reduzca", "ajusta ajuste", "cambia cambie"),
    "fr": ("allume allumez", "éteins éteignez", "ouvre ouvrez", "ferme fermez", "monte montez", "baisse baissez", "règle réglez", "active activez", "désactive désactivez", "augmente augmentez", "diminue diminuez", "lance lancez", "arrête arrêtez"),
    "it": ("accendi accenda", "spegni spenga", "apri", "chiudi chiuda", "alza", "abbassa", "imposta", "attiva", "disattiva", "aumenta", "diminuisci", "avvia"),
    "nl": ("open", "sluit", "verhoog", "verlaag", "schakel", "activeer", "deactiveer", "start", "stop"),
}
NOUNS: dict[str, str] = {
    "de": "licht lichter lampe lampen heizung rollo rollos rollladen jalousie jalousien fernseher musik ventilator steckdose",
    "en": "light lights lamp lamps heating blind blinds curtain curtains tv television music fan plug",
    "pt": "luz luzes lâmpada lâmpadas candeeiro candeeiros aquecimento estore estores persiana persianas cortina cortinas televisão tv música ventoinha tomada",
    "es": "luz luces lámpara lámparas calefacción persiana persianas cortina cortinas televisión tele tv música ventilador enchufe",
    "fr": "lumière lumières lampe lampes chauffage volet volets store stores rideau rideaux télé télévision tv musique ventilateur prise",
    "it": "luce luci lampada lampade riscaldamento tapparella tapparelle tenda tende televisione tv musica ventilatore presa",
    "nl": "licht lichten lamp lampen verwarming rolluik rolluiken gordijn gordijnen tv televisie muziek ventilator stopcontact",
}
# Abstand 1 zu einem Befehl und in der Sprache gebräuchlich (Worthäufigkeit wordfreq, Zipf ab 3)
REAL: dict[str, str] = {
    "de": "aktivieren aktiviert bache cache damme deaktivieren deaktiviert dumme erhohen erhoht erhohte fache hetze lache mach machen macher macho machs macht machte macke manche masche mathe netze offen offene offnen offnet rache sache satze schaft schal schale schalke schall schals schalten schalter schaltet schamt schaut schaute schiess schiesse schliessen schliesst schult schulte sell setz setzen setzt setzte shell sitze smarte sparte staate stadte stall stalle starke starre starrte start starten starter startet starts state statte steel steele stehle steil steile stella stellen stellt stellte stellv steppe still stille stoll stopp stoppen stoppt stoppte storte tell verringern verringert verringerte wache",
    "en": "activated activates arise atop blower bower burn chose clone closed closer closes closet deactivated decreased decreases flower increased increases loner lose loser lover lowe lowers mower omen opec opens oven owen pen power praise raised raises rise rower shop slower smart snitch star stare stark starr stars starts stat step stitch stomp stoop stops stow stuart tart top torn tower turd turf turin turk turns twitch urn witch",
    "pt": "aba abaixa abaixe abe abr abram abrem abreu abri abria abro acender acendeu acre activa active adaga agenda agra alive apagam apagao apagar apaguei ara are atenda atende atila atira atire ativar ativas ativo aumentam aumentar aumentem aumento aura ausente baia baile baita baixar baixas baixei baixo bra buda cabra caixa cativa colocam colocar coloco coloquei coloquem cuba defice definem desativar desligar desligo desliguei desliza diga diminuir diminuiu duda dude faixa fecham fechar fechei fechem fecho ficha flecha juba juda jude kobe lia lida ligam ligar ligas ligo liguei liguem lila lima lina lira lisa lixa liza made mecha mede miuda moda mode mud mudam mudar mudas mudei mudem mudo mula musa muse nativa native nude obra paga pague pude rude sabe sabre siga sob sobem sobre soe some soube sua sub subam subi subia subo subs suga suja suma tive viga",
    "es": "aba abe abr abran abras abren abres abreu abri abria abro acre activan activar activas activo aire aja ajustan ajustar ajustes apagan apagar apago apra ara are arre asusta asuste aumentan aumentar aumenten aumento aura ausente baba babe bae bajan bajar bajas bajen bajes bajo bala bale bana bara basa base bata bate baza bra cabia cabra caja cambian cambiar cambias cambien cambies cambio cerre cierran cierras cierren cierres cierro cierta cuba cumbia deduce desactivar encienden enmienda entienda entiende fabra faja gambia habra habre jaja justa maja nube obra paga pague paja pierre raja reducen reduzcan saba sabe sabra sabre seduce sierra sub suban subas suben subes subi subia subo subs subte suda sue sula suma sume supe suya tierra tube uba zambia",
    "fr": "abaisse activee activer actives allumee allumer allumes allure arete arret arreta arretee arreter arretes arrets augmentee augmenter augmentes baise baisee baises baissee baisser baisses basse batisse bonte caisse conte couvre couvrez dance desactiver diminuee diminuer elance eteint eteints femme ferez ferie feriez ferma fermee fermer fermes ferre ferte firme fonte forme formez germe honte laisse laissez lanca lancee lancer lances lande lane lange louvre mentez monde monet mont monta montee monter montes montre montrez monts monty morte motte oeuvre outre ouvres ponte rance rarete regale regie reglee regler regles regne rouvre terme vance œuvre",
    "it": "abbassi abbasso accedi accende accendo accenna accenni accenti acri ala alba alda alfa alia alla alma alta alzi alzo api apr apra apre april apro ari aspri atri attila attira attive attivi attivo aumenti aumento avvio avvisa balza calza capri cattiva chieda chiedi chiodi chiude chiudo chiusa chiusi diminuisce faccenda importa imposte imposti imposto ovvia pari pegni pri segni spegne spengo spenta spinga",
    "nl": "actiever activeert apen dopen fluit hopen kopen lopen ogen opel opent oren oven owen pen poen schakels schakelt schaken shop sluipt sluis smart snuit spuit staart staat stamt stap stapt star stark stars step stip stoep stof stok stom stomp stopt stort strop stuart stuit suit top verhoogd verhoogt verhoor verlaagd verlaagt verlaat verlang",
}
# Direkt nach dem Befehl und vor einem Gerät verhört: „liga ao aquecimento“ → „liga o aquecimento“
SMALL: dict[str, dict[str, str]] = {
    "en": {"to": "the", "at": "the", "a": "the", "de": "the", "their": "the"},
    "pt": {"ao": "o", "aos": "os", "à": "a", "às": "as", "ou": "o", "do": "o", "da": "a", "dos": "os", "das": "as", "no": "o", "na": "a", "nos": "os", "nas": "as"},
    "es": {"al": "el", "del": "el"},
    "fr": {"au": "le", "aux": "les", "du": "le", "des": "les"},
    "it": {"al": "il", "allo": "lo", "alla": "la", "ai": "i", "agli": "gli", "alle": "le", "del": "il", "dello": "lo", "della": "la", "dei": "i", "degli": "gli", "delle": "le"},
}
