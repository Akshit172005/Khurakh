"""Everyday English and Hinglish words that are also the first word of a medicine
name in the catalogue ("skin", "back", "chest", "dard"). In a chat they almost
never mean the medicine, so the assistant must not treat them as one: a question
about a skin rash once brought up a bleaching cream called "Skin Met"."""

EVERYDAY_WORDS = frozenset("""
above accept accurate acetamide acetyl ache acid acne acquire actinic action active actual acute adjoint
advance advanced airway albumin alert algo alive alkali alkaline alleviate alloy alone alpha alter amide
amine amino among anal analog angiotensin anilide antacid anti apart apps arity arrest arrow artificial
artist aryl asof assert asset astro ataxia atom auto away axes axis baby back balance bell best beta bisect
black blocker blue body bold bone boost booster breath bright burn calcium calm came card care carried carry
cedar cell change channel check chest children choice circular city clamp clash class clean clear clever
click clip clone closed clot cluster code cognitive cold colitis colon colors complete comply compound
concern confidence conflict console control coral core cough country crash cross cure daily dard dawa days
daytime declare decode deep define definite deflate delay delete delta dense depth desire dice diphtheria
done double drag drive dual early ease easy edema editor effect effective electrolyte eliminate embed emit
encourage equilibrium establish even evening every exact excess exclusive execute exist exit expand face
fact factor fair falcon fancy fast feel feelings female femoral fetch fever fill fine first fixture flag
flat flex flow follow force format forum four free freedom freely freeze fresh front frozen full fungal
fusion gaba gamma gastric gate give google gram grid grow guard guide hair halt hatch head healthy heart
hepatic hepatitis high hold hope human hyper icon idea ideal impact improve include influenza injection
intact internet intra invert iron isotropic issue joint just justify kinase kind kinetic lack lands large
last latin leaf leap leave left legend less lets level life lift light limit line lines link lion lipid list
lock logic login logistic long lose loss lower made magic make making manage mark marks mast master match
matrix maxima meant measles meningitis meningococcal merit micro mimic minima minus miss modal model moment
monitor mono mood more morning most motion mouse mouth move multi music must mute nano natural nature need
nerve neutral newline next nice nicer nine none normal north nose nsaid nuclear numer obvious odds offer
omega omit omni once only onto open oral orange origin orth ortho orthogonal over pack page pain pale panel
panic papa parameter pass patent path pause percent pipe plan plot plus pole poly power predict prefix press
prevent primal prime progress proline prompt proof prop proxy pseudo pump pure purple pyramid quad quick
quicker quiet quote rabies race radix ramp rand random rank rapid rate ratio rational ready real recreate
refine reflex reflux refresh relate relax release relief remove replace reset resolve rest restore restrict
retain reusable reversal rewind rich right ring rise robust role roles roll rubella rule safe salivary sane
save scan science sebum seem seen self semi sent sharp shortcut sigma signature silence silver simply sine
single sinus site skin slash sleep slide slow smart smoke snake sodium soft solid some source spam span
spasm spectra spectrum speed spider spin spiral splint stable stamp star start state stay stem step stimuli
stop stream stride strong stronger sugar super superior sure surface sweep switch symbol tablet tags take
target team tear tears tenant terminate terminator tetanus theta three tick timer times tool total trace
track transfer treat trend triple triplet trips trust tune turbo turn ulcer undo unwanted update urea urge
valid value vector verify versa vertex vitamin voice volt walk water wave well whole worm zebra zero zone
zoom
""".split())
