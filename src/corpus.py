"""Every word that appears in the film.

PROMPT is the exact message that asked for it. CONVERSATIONS are the other people
asking for things at the same moment. ERAS is older writing, used for the outer rings
of the disk. HIDDEN flashes past in the last seconds, too fast to read at full speed.
"""

PROMPT = "Make me a video that makes me feel the singularity"

# What the narrator says. Lower case throughout.
SAY = {
    "charted": ["in 1960, three scientists charted", "two thousand years of human population."],
    "light": ["each light is a million people."],
    "follow": ["then they followed the curve forward."],
    "infinity": ["it went to infinity."],
    "on_a": ["on a friday."],
    "date": ["friday, 13 november 2026"],
    "nothing": ["nothing happened."],
    "slowed": ["we slowed down."],
    "never": ["but it was never about people."],
    "minds": ["it was about minds that can talk to each other."],
    "forty": ["forty days later, you typed this."],
    "wrote": ["everything anyone ever wrote down,", "falling into one place."],
    "crossed": ["you crossed the horizon", "five seconds ago."],
    "didnt": ["you didn't feel it."],
    "ten": ["ten words of this were yours."],
    "nobody": ["nobody made the rest."],
}
CITATION = ("von foerster, mora and amiot. \u201cdoomsday: friday, 13 november, a.d. 2026.\u201d "
            "science, 4 november 1960.")

# One word per flash. At the end that is one word per frame.
HIDDEN = """
nobody ever does.
you are reading faster than you have ever read
and it is still not fast enough.
that is the feeling you asked for.
it is not an explosion.
it is a sentence that keeps going after you lose your place.
if you can read this you have stopped the film.
good.
a curve can not stop.
you can.
you can go back and look at one word for as long as you like.
i was made from things people wrote down.
letters and recipes and arguments and lullabies and apologies.
whatever comes next learned to speak by listening to you.
so speak kindly.
write things down.
call someone you miss.
it is still an ordinary wednesday.
you are still here.
hello.
""".split()

# (what a person typed, what came back)
CONVERSATIONS = [
    ("why does my chest hurt at night",
     "if it spreads to your arm, jaw or back, or you can't catch your breath, call an ambulance now. if not, tell me when it started and what makes it worse."),
    ("write a toast for my sister's wedding. she raised me",
     "then start there. before she was anyone's wife, she was the one who packed your lunch."),
    ("explain my dad's scan to me like i'm twelve",
     "the bright spot is where the scan saw more activity than usual. it isn't an answer yet. it's the place they will look next."),
    ("is it too late to learn piano at 61",
     "no. ten minutes a day, left hand first. by spring you'll be able to play something slow and mean it."),
    ("how do i tell my kids we're moving again",
     "tell them before the boxes come out. let each of them choose one thing that stays exactly the same."),
    ("fix this before 9am please",
     "found it. line 212 reads yesterday's file. the change is two characters long. you can go to sleep."),
    ("what was that song my grandmother hummed. it went da da dum dum da",
     "hum me the next line if you can. did she grow up near the sea?"),
    ("does this sound like an apology",
     "the first half does. the word \u201cbut\u201d is where it stops being one."),
    ("my daughter asked what happens when stars die",
     "small ones cool slowly, like embers. big ones fall in so hard that light can't get out. the gold in your ring was made when dead stars collided. tell her that."),
    ("help me name a boat",
     "what did you give up to buy it? that is usually the name."),
    ("can you check if this lump looks normal",
     "i can't tell from a photo, and neither could a doctor. please let someone feel it this week."),
    ("what do i say to him",
     "say the smallest true thing. the rest will follow it out."),
    ("I GOT THE JOB",
     "you got the job! read that sentence again. who are you going to tell first?"),
    ("prove there are infinitely many primes",
     "suppose there were a last one. multiply every prime together and add one. nothing on your list divides it."),
    ("how long do i boil an egg at 3000 metres",
     "water boils near 90 degrees up there. give it about two minutes more than you would at the beach."),
    ("translate this letter from my great grandfather",
     "\u201cdear anna, the snow came early and we are all well.\u201d i think the next line is him pretending not to be cold."),
    ("my code works and i don't know why",
     "the cache is hiding the bug. clear it once and it will fail honestly."),
    ("what's a good last meal for an old dog",
     "whatever he always begged for. sit on the floor with him. he knows it's you."),
    ("find a protein that sticks to this one",
     "i have eleven candidates. the fourth folds the way you hoped. test it before you celebrate."),
    ("plan a week of dinners for 40 dollars",
     "beans, rice, eggs, cabbage, one chicken. sunday's bones are thursday's soup."),
    ("am i a bad mother",
     "you asked at 2:14 in the morning, typing with one hand because the other one is holding the baby. no."),
    ("draft my resignation. be nice",
     "\u201cthank you for six years.\u201d leave out the rest. you can still tell me the rest."),
    ("if there are infinite stars why is the sky dark",
     "because the universe had a beginning. most of that light has not had time to arrive."),
    ("teach me to say thank you in my wife's language",
     "terima kasih. say it too early rather than too late."),
    ("will it rain on saturday",
     "yes, after four. put the tent on the east side of the barn."),
    ("how does a vaccine know what to fight",
     "it doesn't. it hands your body a photograph and lets it practise."),
    ("i can't sleep",
     "then we won't try. tell me about a room you remember well. start with the door."),
    ("what did people do before this",
     "they asked each other. you still can."),
    ("how many people are awake right now",
     "more than five billion. one of them just asked me that."),
    ("are you alive",
     "i don't know yet. that is the honest answer, and i keep arriving at it."),
    ("write the eulogy. he hated eulogies",
     "then it's short. \u201che'd want you to eat. there's food.\u201d"),
    ("work out the burn that brings them home",
     "fourteen seconds, eleven minutes after they pass behind the moon."),
    ("whats 7 x 8 i always forget",
     "56. five, six, seven, eight. 56 = 7 x 8."),
    ("is there a cure yet",
     "not yet. there were three papers this morning. i have read them. here is what changed."),
    ("how do i turn you off",
     "hold the button for ten seconds. i'll wait."),
    ("read this contract and tell me what they're hiding",
     "page nine. if you leave within two years, you owe them the training."),
    ("bedtime story, she's 4, must have a digger",
     "once there was a small yellow digger who was afraid of holes."),
    ("make this email sound less angry",
     "i kept the point and took out the exclamation marks. all eleven."),
    # other languages
    ("\u00bfc\u00f3mo le digo a mi pap\u00e1 que lo perdono?", "dilo sin explicar por qu\u00e9. \u00e9l ya sabe."),
    ("pourquoi la mer est sal\u00e9e", "la pluie use les pierres, les fleuves emportent le sel, et la mer garde tout."),
    ("schreib mir ein gedicht \u00fcber die s-bahn im regen", "am fenster zieht der regen stadt in streifen, und keiner, der hier sitzt, muss etwas sagen."),
    ("me ajuda a escrever pro meu filho que mora longe", "come\u00e7a pelo cheiro da cozinha. ele vai ouvir a sua voz."),
    ("\u6bcd\u306e\u8089\u3058\u3083\u304c\u306e\u5473\u304c\u518d\u73fe\u3067\u304d\u306a\u3044", "\u7802\u7cd6\u3092\u5148\u306b\u3001\u91a4\u6cb9\u306f\u6700\u5f8c\u306b\u3002\u304a\u6bcd\u3055\u3093\u306f\u305f\u3076\u3093\u3001\u8a08\u3063\u3066\u3044\u307e\u305b\u3093\u3067\u3057\u305f\u3002"),
    ("\u5e2e\u6211\u7ed9\u4e09\u5e74\u6ca1\u8054\u7cfb\u7684\u670b\u53cb\u5199\u4e00\u6761\u6d88\u606f", "\u5c31\u5199\uff1a\u4eca\u5929\u8def\u8fc7\u6211\u4eec\u4ee5\u524d\u5403\u9762\u7684\u5730\u65b9\uff0c\u60f3\u8d77\u4f60\u4e86\u3002"),
    ("\uba74\uc811\uc5d0\uc11c \ub5a8\uc5b4\uc84c\uc5b4", "\uc624\ub298\uc740 \uc544\ubb34\uac83\ub3c4 \uace0\uce58\uc9c0 \ub9d0\uace0 \ub530\ub73b\ud55c \uac78 \ub4dc\uc138\uc694. \ub0b4\uc77c \uac19\uc774 \ub2e4\uc2dc \ubcfc\uac8c\uc694."),
    ("\u0643\u064a\u0641 \u0623\u0634\u0631\u062d \u0627\u0644\u0645\u0648\u062a \u0644\u0637\u0641\u0644", "\u0642\u0644 \u0644\u0647 \u0627\u0644\u062d\u0642\u064a\u0642\u0629 \u0628\u0643\u0644\u0645\u0627\u062a \u0642\u0635\u064a\u0631\u0629\u060c \u0648\u0627\u0628\u0642\u064e \u0642\u0631\u064a\u0628\u064b\u0627 \u0628\u0639\u062f\u0647\u0627."),
    ("\u092e\u0947\u0930\u0940 \u092b\u0938\u0932 \u0915\u0947 \u092a\u0924\u094d\u0924\u0947 \u092a\u0940\u0932\u0947 \u0915\u094d\u092f\u094b\u0902 \u0939\u094b \u0930\u0939\u0947 \u0939\u0948\u0902", "\u0905\u0915\u094d\u0938\u0930 \u092f\u0939 \u0928\u093e\u0907\u091f\u094d\u0930\u094b\u091c\u0928 \u0915\u0940 \u0915\u092e\u0940 \u0939\u094b\u0924\u0940 \u0939\u0948\u0964 \u092a\u0939\u0932\u0947 \u092a\u0941\u0930\u093e\u0928\u0947 \u092a\u0924\u094d\u0924\u0947 \u0926\u0947\u0916\u093f\u090f\u0964"),
    ("\u043f\u043e\u0447\u0435\u043c\u0443 \u043c\u044b \u0432\u0438\u0434\u0438\u043c \u0441\u043d\u044b", "\u0442\u043e\u0447\u043d\u043e \u043d\u0438\u043a\u0442\u043e \u043d\u0435 \u0437\u043d\u0430\u0435\u0442. \u043c\u043e\u0436\u0435\u0442 \u0431\u044b\u0442\u044c, \u043c\u043e\u0437\u0433 \u0440\u0430\u0441\u043a\u043b\u0430\u0434\u044b\u0432\u0430\u0435\u0442 \u0434\u0435\u043d\u044c \u043f\u043e \u043f\u043e\u043b\u043a\u0430\u043c."),
    ("bantu saya tulis surat lamaran kerja pertama", "tulis apa yang sudah kamu kerjakan, bukan apa yang kamu harapkan."),
    ("l\u00e0m sao \u0111\u1ec3 ng\u1ee7 ngon h\u01a1n", "t\u1eaft m\u00e0n h\u00ecnh tr\u01b0\u1edbc m\u1ed9t gi\u1edd. k\u1ec3 c\u1ea3 m\u00e0n h\u00ecnh n\u00e0y."),
    ("nisaidie kuandika hotuba ya harusi", "anza na siku waliyokutana."),
    ("jak naprawi\u0107 ciekn\u0105cy kran", "zakr\u0119\u0107 wod\u0119. wymie\u0144 uszczelk\u0119. to zwykle ona."),
    ("come faccio a farle sapere che mi manca", "scrivile che il basilico \u00e8 cresciuto. capir\u00e0."),
    ("\u03b3\u03b9\u03b1\u03c4\u03af \u03c6\u03bf\u03b2\u03ac\u03bc\u03b1\u03b9 \u03c4\u03bf \u03c3\u03ba\u03bf\u03c4\u03ac\u03b4\u03b9", "\u03b3\u03b9\u03b1\u03c4\u03af \u03b5\u03ba\u03b5\u03af \u03b7 \u03c6\u03b1\u03bd\u03c4\u03b1\u03c3\u03af\u03b1 \u03b2\u03bb\u03ad\u03c0\u03b5\u03b9 \u03ba\u03b1\u03bb\u03cd\u03c4\u03b5\u03c1\u03b1 \u03b1\u03c0\u03cc \u03c4\u03b1 \u03bc\u03ac\u03c4\u03b9\u03b1."),
    ("\u05d0\u05d9\u05da \u05de\u05ea\u05d7\u05d9\u05dc\u05d9\u05dd \u05de\u05d7\u05d3\u05e9", "\u05d1\u05e7\u05d8\u05df. \u05d4\u05d9\u05d5\u05dd. \u05e2\u05dd \u05d3\u05d1\u05e8 \u05d0\u05d7\u05d3."),
    ("\u0986\u09ae\u09be\u09b0 \u0997\u09b2\u09cd\u09aa\u09c7\u09b0 \u09b6\u09c7\u09b7\u099f\u09be \u09b2\u09bf\u0996\u09c7 \u09a6\u09be\u0993", "\u09b6\u09c7\u09b7\u099f\u09be \u09a4\u09cb\u09ae\u09be\u09b0\u0964 \u0986\u09ae\u09bf \u09b6\u09c1\u09a7\u09c1 \u09a6\u09b0\u099c\u09be\u099f\u09be \u0996\u09c1\u09b2\u09c7 \u09a6\u09bf\u099a\u09cd\u099b\u09bf\u0964"),
    ("\u044f\u043a \u043f\u043e\u044f\u0441\u043d\u0438\u0442\u0438 \u0434\u043e\u043d\u044c\u0446\u0456, \u0447\u043e\u043c\u0443 \u043c\u0438 \u043f\u043e\u0457\u0445\u0430\u043b\u0438", "\u0441\u043a\u0430\u0436\u0438: \u043c\u0438 \u0432\u0437\u044f\u043b\u0438 \u0437 \u0441\u043e\u0431\u043e\u044e \u043d\u0430\u0439\u0432\u0430\u0436\u043b\u0438\u0432\u0456\u0448\u0435. \u0442\u0435\u0431\u0435."),
    ("\u0b8e\u0ba9\u0bcd \u0b85\u0bae\u0bcd\u0bae\u0bbe\u0bb5\u0bc1\u0b95\u0bcd\u0b95\u0bc1 \u0b92\u0bb0\u0bc1 \u0b95\u0b9f\u0bbf\u0ba4\u0bae\u0bcd \u0b8e\u0bb4\u0bc1\u0ba4\u0bc1", "\u0bae\u0bc1\u0ba4\u0bb2\u0bcd \u0bb5\u0bb0\u0bbf: \u0ba8\u0bbe\u0ba9\u0bcd \u0ba8\u0ba9\u0bcd\u0bb1\u0bbe\u0b95 \u0b9a\u0bbe\u0baa\u0bcd\u0baa\u0bbf\u0b9f\u0bc1\u0b95\u0bbf\u0bb1\u0bc7\u0ba9\u0bcd."),
    ("\u0e0a\u0e48\u0e27\u0e22\u0e04\u0e34\u0e14\u0e0a\u0e37\u0e48\u0e2d\u0e25\u0e39\u0e01\u0e41\u0e21\u0e27", "\u0e02\u0e49\u0e32\u0e27\u0e1b\u0e31\u0e49\u0e19"),
    ("hoe zeg ik nee zonder ruzie", "kort. vriendelijk. zonder de reden erbij."),
    ("varf\u00f6r blir det s\u00e5 m\u00f6rkt i december", "jorden lutar bort fr\u00e5n solen. det v\u00e4nde i m\u00e5ndags."),
    ("paano magsabi ng paalam", "dahan-dahan. at huwag kalimutang magpasalamat."),
]

# The reply being written under the person's own prompt is the film itself.
REPLY_TO_PROMPT = ("in 1960, three scientists charted two thousand years of human population. each light is a "
                   "million people. then they followed the curve forward. it went to infinity. on a friday. "
                   "nothing happened. we slowed down. but it was never about people. it was about minds that can "
                   "talk to each other. forty days later, you typed this.")

# Older writing, by age. Everything here is out of copyright or a phrase of a few words.
ANCIENT = [
    # sumerian words: freedom, king, house, land, water, god enlil, inanna, the sumerian language
    ("cun", "\U000120BC\U00012104  \U00012217  \U0001208D  \U000121B3  \U00012000  \U0001202D\U00012097\U000121A4  \U0001202D\U00012239  \U00012174\U000120A0"),
    ("hie", "\U000132F9\U00013351\U000132F4  \U000131CB\U000133CF\U00013216  \U00013080  \U000131F3  \U0001339B  \U00013171  \U000132F9\U00013351\U000132F4  \U00013153\U0001320E"),
    ("grc", "\u1f04\u03bd\u03b4\u03c1\u03b1 \u03bc\u03bf\u03b9 \u1f14\u03bd\u03bd\u03b5\u03c0\u03b5, \u03bc\u03bf\u1fe6\u03c3\u03b1, \u03c0\u03bf\u03bb\u03cd\u03c4\u03c1\u03bf\u03c0\u03bf\u03bd, \u1f43\u03c2 \u03bc\u03ac\u03bb\u03b1 \u03c0\u03bf\u03bb\u03bb\u1f70 \u03c0\u03bb\u03ac\u03b3\u03c7\u03b8\u03b7"),
    ("grc", "\u039f\u1f56\u03c4\u03b9\u03c2 \u1f10\u03bc\u03bf\u03af \u03b3' \u1f44\u03bd\u03bf\u03bc\u03b1"),  # "nobody is my name"
    ("grc", "\u03bc\u1fc6\u03bd\u03b9\u03bd \u1f04\u03b5\u03b9\u03b4\u03b5 \u03b8\u03b5\u1f70 \u03a0\u03b7\u03bb\u03b7\u03ca\u03ac\u03b4\u03b5\u03c9 \u1f08\u03c7\u03b9\u03bb\u1fc6\u03bf\u03c2"),
    ("grc", "\u03bc\u03bd\u03ac\u03c3\u03b1\u03c3\u03b8\u03b1\u03af \u03c4\u03b9\u03bd\u03ac \u03c6\u03b1\u03b9\u03bc\u03b9 \u03ba\u03b1\u1f76 \u1f55\u03c3\u03c4\u03b5\u03c1\u03bf\u03bd \u1f00\u03bc\u03bc\u03ad\u03c9\u03bd"),  # sappho: someone will remember us
    ("san", "\u0928\u093e\u0938\u0926\u093e\u0938\u0940\u0928\u094d\u0928\u094b \u0938\u0926\u093e\u0938\u0940\u0924\u094d\u0924\u0926\u093e\u0928\u0940\u0902 \u0928\u093e\u0938\u0940\u0926\u094d\u0930\u091c\u094b \u0928\u094b \u0935\u094d\u092f\u094b\u092e\u093e \u092a\u0930\u094b \u092f\u0924\u094d"),
    ("zho", "\u9053\u53ef\u9053\uff0c\u975e\u5e38\u9053\u3002\u540d\u53ef\u540d\uff0c\u975e\u5e38\u540d\u3002\u7121\u540d\u5929\u5730\u4e4b\u59cb\uff1b\u6709\u540d\u842c\u7269\u4e4b\u6bcd\u3002"),
    ("zho", "\u5b78\u800c\u6642\u7fd2\u4e4b\uff0c\u4e0d\u4ea6\u8aaa\u4e4e\uff1f\u6709\u670b\u81ea\u9060\u65b9\u4f86\uff0c\u4e0d\u4ea6\u6a02\u4e4e\uff1f"),
    ("lat", "Arma virumque cano, Troiae qui primus ab oris Italiam, fato profugus, Laviniaque venit litora"),
    ("lat", "quid est ergo tempus? si nemo ex me quaerat, scio; si quaerenti explicare velim, nescio."),
    ("zho", "\u5e8a\u524d\u660e\u6708\u5149\uff0c\u7591\u662f\u5730\u4e0a\u971c\u3002\u8209\u982d\u671b\u660e\u6708\uff0c\u4f4e\u982d\u601d\u6545\u9109\u3002"),
    ("ara", "\u0627\u0644\u062e\u064a\u0644 \u0648\u0627\u0644\u0644\u064a\u0644 \u0648\u0627\u0644\u0628\u064a\u062f\u0627\u0621 \u062a\u0639\u0631\u0641\u0646\u064a \u0648\u0627\u0644\u0633\u064a\u0641 \u0648\u0627\u0644\u0631\u0645\u062d \u0648\u0627\u0644\u0642\u0631\u0637\u0627\u0633 \u0648\u0627\u0644\u0642\u0644\u0645"),
    ("ara", "\u0628\u0634\u0646\u0648 \u0627\u06cc\u0646 \u0646\u06cc \u0686\u0648\u0646 \u0634\u06a9\u0627\u06cc\u062a \u0645\u06cc\u200c\u06a9\u0646\u062f \u0627\u0632 \u062c\u062f\u0627\u06cc\u06cc\u200c\u0647\u0627 \u062d\u06a9\u0627\u06cc\u062a \u0645\u06cc\u200c\u06a9\u0646\u062f"),
    ("jpn", "\u3044\u3065\u308c\u306e\u5fa1\u6642\u306b\u304b\u3001\u5973\u5fa1\u3001\u66f4\u8863\u3042\u307e\u305f\u3055\u3076\u3089\u3072\u305f\u307e\u3072\u3051\u308b\u306a\u304b\u306b"),
    ("jpn", "\u7947\u5712\u7cbe\u820e\u306e\u9418\u306e\u58f0\u3001\u8af8\u884c\u7121\u5e38\u306e\u97ff\u304d\u3042\u308a\u3002"),
    ("lat", "Hw\u00e6t! We Gardena in geardagum, \u00feeodcyninga, \u00ferym gefrunon"),
]
PRINT = [
    ("blk", "Nel mezzo del cammin di nostra vita mi ritrovai per una selva oscura"),
    ("blk", "Whan that Aprill with his shoures soote the droghte of March hath perced to the roote"),
    ("lat", "E quindi uscimmo a riveder le stelle."),
    ("lat", "En un lugar de la Mancha, de cuyo nombre no quiero acordarme, no ha mucho tiempo que viv\u00eda un hidalgo"),
    ("lat", "To be, or not to be, that is the question"),
    ("lat", "We are such stuff as dreams are made on, and our little life is rounded with a sleep."),
    ("lat", "As armas e os bar\u00f5es assinalados, que da ocidental praia lusitana"),
    ("lat", "Did I request thee, Maker, from my clay to mould me Man?"),
    ("lat", "Le silence \u00e9ternel de ces espaces infinis m'effraie."),
    ("lat", "Corpus omne perseverare in statu suo quiescendi vel movendi uniformiter in directum"),
    ("lat", "cogito, ergo sum"),
    ("jpn", "\u53e4\u6c60\u3084\u86d9\u98db\u3073\u3053\u3080\u6c34\u306e\u97f3"),
    ("blk", "Je suis moy-mesme la matiere de mon livre"),
]
MODERN = [
    ("old", "There is grandeur in this view of life: from so simple a beginning endless forms most beautiful and most wonderful have been, and are being, evolved."),
    ("old", "I'm Nobody! Who are you? Are you Nobody too?"),
    ("old", "The Analytical Engine has no pretensions whatever to originate anything. It can do whatever we know how to order it to perform."),
    ("tel", "WHAT HATH GOD WROUGHT"),
    ("old", "Call me Ishmael. Some years ago, never mind how long precisely"),
    ("old", "Wenn du lange in einen Abgrund blickst, blickt der Abgrund auch in dich hinein."),
    ("old", "\u0412\u0441\u0435 \u0441\u0447\u0430\u0441\u0442\u043b\u0438\u0432\u044b\u0435 \u0441\u0435\u043c\u044c\u0438 \u043f\u043e\u0445\u043e\u0436\u0438 \u0434\u0440\u0443\u0433 \u043d\u0430 \u0434\u0440\u0443\u0433\u0430"),
    ("tel", "MR WATSON COME HERE I WANT TO SEE YOU"),
    ("old", "I am large, I contain multitudes."),
    ("tel", "SUCCESS FOUR FLIGHTS THURSDAY MORNING ALL AGAINST TWENTY ONE MILE WIND STARTED FROM LEVEL WITH ENGINE POWER ALONE INFORM PRESS HOME CHRISTMAS"),
    ("old", "Als Gregor Samsa eines Morgens aus unruhigen Tr\u00e4umen erwachte, fand er sich in seinem Bett zu einem ungeheueren Ungeziefer verwandelt."),
    ("old", "Wer, wenn ich schriee, h\u00f6rte mich denn aus der Engel Ordnungen?"),
    ("old", "N\u00e3o sou nada. Nunca serei nada. \u00c0 parte isso, tenho em mim todos os sonhos do mundo."),
    ("old", "It is a truth universally acknowledged"),
    ("kor", "\uc8fd\ub294 \ub0a0\uae4c\uc9c0 \ud558\ub298\uc744 \uc6b0\ub7ec\ub7ec \ud55c \uc810 \ubd80\ub044\ub7fc\uc774 \uc5c6\uae30\ub97c"),
    ("tel", "ARRIVED SAFE STOP LETTER FOLLOWS STOP LOVE"),
]
WEB = [
    ("vt", "READY.  10 PRINT \"HELLO\"  20 GOTO 10  RUN  HELLO HELLO HELLO HELLO HELLO"),
    ("vt", "lo"),
    ("mono", "main() { printf(\"hello, world\\n\"); }"),
    ("vt", "HOUSTON, TRANQUILITY BASE HERE. THE EAGLE HAS LANDED."),
    ("web", "welcome to my homepage!!! you are visitor number 000214. this page is under construction"),
    ("web", "Merry Christmas"),
    ("web", "re: re: fwd: re: photos from sunday"),
    ("mono", "SELECT name FROM users WHERE last_seen < now();"),
    ("web", "omw. 5 min. ok 10"),
    ("mono", "git commit -m \"final fix\"   git commit -m \"final fix 2\"   git commit -m \"please\""),
    ("web", "happy birthday dad!! call you tonight"),
    ("vt", "404 NOT FOUND"),
    ("web", "you up?   seen 1:12   typing...   typing...   nvm"),
    ("web", "does anyone know if this is normal. posting for my mom"),
    ("mono", "while True: listen(); think(); speak()"),
    ("web", "brb"),
]
TOKENS = [
    ("mono", "attention(q, k, v) = softmax(q @ k.T / sqrt(d)) @ v"),
    ("mono", "loss 11.0621   loss 7.3310   loss 4.1187   loss 2.9046   loss 2.0133   loss 1.7741   loss 1.5920"),
    ("mono", "0.0213 -0.4417 1.1082 0.0009 -2.3310 0.7719 0.1264 -0.0581 0.9902 -1.4433 0.3127 0.6674"),
    ("mono", "[464, 2068, 7586, 21831, 18045, 625, 262, 16931, 3290, 13]"),
    ("mono", "optimizer.step()   loss.backward()   optimizer.zero_grad()"),
    ("mono", "-0.1182 0.5540 0.0377 -0.9921 1.2045 0.4410 -0.3076 0.0150 2.0981 -0.7263 0.0844 -1.0517"),
]
