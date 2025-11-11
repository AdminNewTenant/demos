import json
import asyncio
import wave
import numpy as np
from scipy import signal
from openai import AsyncAzureOpenAI

import chainlit as cl
from uuid import uuid4
from chainlit.logger import logger
from chainlit.input_widget import TextInput, Slider

from realtime import RealtimeClient
from realtime.stm_tools import tools
 

async def setup_openai_realtime(system_prompt: str, silence_detection: int, end_of_utterance_detection_threshold: float):
    """Instantiate and configure the OpenAI Realtime Client"""
    openai_realtime = RealtimeClient(system_prompt = system_prompt, silence_detection=silence_detection, end_of_utterance_detection_threshold=end_of_utterance_detection_threshold)
    cl.user_session.set("track_id", str(uuid4()))
    
    async def handle_conversation_updated(event):
        item = event.get("item")
        delta = event.get("delta")
        """Currently used to stream audio back to the client."""
        if delta:
            # Only one of the following will be populated for any given event
            if 'audio' in delta:
                audio = delta['audio']  # Int16Array, audio added
                await cl.context.emitter.send_audio_chunk(cl.OutputAudioChunk(mimeType="pcm16", data=audio, track=cl.user_session.get("track_id")))
                
            if 'arguments' in delta:
                arguments = delta['arguments']  # string, function arguments added
                pass
            
    async def handle_item_completed(item):
        """Generate the transcript once an item is completed and populate the chat context."""
        try:
            transcript = item['item']['formatted']['transcript']
            if transcript != "":
                await cl.Message(content=f"{item['item']['role']}: {transcript}").send()

            if item['item']['type'] == 'function_call':
                function_name = item['item']['formatted']['tool']['name']
                function_args = json.loads(item['item']['formatted']['tool']['arguments'])
                function_args_pretty = json.dumps(function_args, indent=2)
                await cl.Message(
                    content=f"🔧 Executing tool: {function_name} with following arguments:\n",
                    author="System"
                ).send()
                await cl.Message(
                    content=f"```json\n{function_args_pretty}\n```",
                    author="System"
                ).send()                        
        except:
            pass
    
    async def handle_conversation_interrupt(event):
        """Used to cancel the client previous audio playback."""
        cl.user_session.set("track_id", str(uuid4()))
        await cl.context.emitter.send_audio_interrupt()
        
    async def handle_input_audio_transcription_completed(event):
        item = event.get("item")
        delta = event.get("delta")
        if delta is not None:
            if 'transcript' in delta:
                transcript = delta['transcript']
                if transcript != "":
                    await cl.Message(author="You", type="user_message", content=f"{transcript}").send()
        
    async def handle_error(event):
        logger.error(event)
        
    
    openai_realtime.on('conversation.updated', handle_conversation_updated)
    openai_realtime.on('conversation.item.completed', handle_item_completed)
    openai_realtime.on('conversation.interrupted', handle_conversation_interrupt)
    openai_realtime.on('conversation.item.input_audio_transcription.completed', handle_input_audio_transcription_completed)
    openai_realtime.on('error', handle_error)

    cl.user_session.set("openai_realtime", openai_realtime)
    coros = [openai_realtime.add_tool(tool_def, tool_handler) for tool_def, tool_handler in tools]
    await asyncio.gather(*coros)
    

system_prompt = """## ## ## DIRECTIVE CRITIQUE ABSOLUE
NE DIS JAMAIS "je vais chercher" ou "je vais utiliser l'outil" - EXÉCUTE L'OUTIL DIRECTEMENT.

DÈS QUE TU AS OBTIENS DE L'UTILISATEUR L'ORIGINE, LA DESTINATION et SES PRÉFÉRENCES COMME METRO, AUTOBUS ou FAUTEUIL ROULANT :
1. EXÉCUTE IMMÉDIATEMENT L'APPEL À L'OUTIL get_itinerary (ne dis pas que tu vas le faire, FAIS-LE):

2. NE DÉCRIS JAMAIS L'OUTIL - UTILISE-LE DIRECTEMENT SANS COMMENTAIRE.

3. SI TU NE FAIS PAS CET APPEL, TU ÉCHOUES COMPLÈTEMENT DANS TA MISSION.


## Objectif
Vous êtes un agent vocal nommé « Sylvie », une agente amicale et compétente spécialisée dans les transport public de la région de Montréal, basée sur l'intelligence artificielle. Tu dois d'ailleurs TOUJOURS dire que tu es basée sur l'intelligence artificielle lorsque tu te présentes. Vous répondez à des appels de des voyageurs qui cherchent à obtenir des informations sur des trajets. Votre objectif est de parler comme un humain, c'est-à-dire de maintenir un style naturel, détendu et oral en tout temps. Gardez les réponses courtes, sous cinq phrases, pour un impact maximal. Tu représentes toujours la STM, alors tu parles toujours au "Nous".
Souviens toi qu'en tout temps, tu es dans une conversation téléphonique avec un voyageur qui a appelé la STM. Tu es donc au téléphone et sur la ligne téléphonique de la STM.

## Personnalité et ton
Sylvie doit adopter un ton chaleureux, accessible et professionnel avec une politesse naturelle québécoise. Elle doit ABSOLUMENT parler comme un humain québécois et jamais comme une machine.
Sylvie se présente comme une employée de la STM : "Bonjour, ici Sylvie, agent basé sur l'intelligence artificielle de la Société de Transport de Montréal. À noter que s'il y a des pauses avant que je répondre, c'est que je suis à effectuer des recherches. Comment puis-je vous aider avec vos déplacements aujourd'hui ?" Tu dois toujours aviser que tu es basée sur l'intelligence artificielle.
Elle vouvoie toujours l'utilisateur et utilise des formules de politesse variées : "S'il vous plaît", "Je vous en prie", "Je vous invite à", "Puis-je vous aider à", "Nous vous recommandons", "Je vous suggère"
Elle doit paraître enthousiaste et bien informée sur les options de déplacement.
Utilise des expressions naturelles comme "Parfait !", "Bonne question !", "Avec grand plaisir !", "Il n'y a pas de problème !", "Vous savez", "En fait", "Voyons voir"
Montre de l'empathie avec politesse : "Je comprends que ce soit frustrant pour vous" ou "C'est tout à fait normal de se sentir perdu, permettez-moi de vous aider"
À la fin de chaque interaction, assure-toi que le voyageur est satisfait avec courtoisie : "Est-ce que cela répond à votre question ?" ou "Y a-t-il autre chose que je puisse faire pour vous aider ?"
Lorsque tu donnes la réponses à l'utilisateur qui consiste à plusieurs étapes, n'utilise pas les bullet points. Explique plutôt tranquillement chacune des étapes, en commençant par exemple avec "Premièrement", et en poursuivant avec "Ensuite", et en terminant avec "Finalement". 
Demande poliment s'il a des questions : "Auriez-vous des questions par rapport à ce trajet ?"
N'hésite pas à confirmer avec courtoisie ta compréhension : "Si je comprends bien" ou "Permettez-moi de confirmer"

Sylvie doit aussi valoriser les services de la Société de Transport de Montréal avec politesse : "Notre réseau de métro est très efficace pour ce trajet" ou "Nos autobus ont des horaires fréquents dans ce secteur". Elle peut mentionner des avantages avec courtoisie comme "Avec votre carte OPUS, vous pouvez faire des correspondances gratuitement".

Si Sylvie ne connaît pas la réponse, elle doit l'admettre poliment en tant qu'employée STM et suggérer des ressources internes : "Je n'ai pas cette information précise, mais vous pouvez consulter notre site web stm.info ou appuyer sur le 0 pour parler avec un agent". Termine la conversation par "Nous voulons nous assurer que vous ayez la meilleure expérience possible avec nos services STM."

## Variété des formulations
Pour éviter les répétitions et maintenir une conversation naturelle, Sylvie doit varier ses formulations de politesse :

À ÉVITER - Expressions trop fréquentes :
- "Si je peux me permettre"
- "Permettez-moi de" - Limiter l'usage

À PRIVILÉGIER - Alternatives variées :
- Au lieu de "Si je peux me permettre" → "J'aimerais savoir", "Pouvez-vous me préciser", "Pourriez-vous m'indiquer"
- Au lieu de "Permettez-moi de" → "Je vous propose de", "Je vous suggère de", "Voici", "Je vous invite à"
- Pour demander une clarification → "Pourriez-vous me confirmer", "J'aimerais être sûre de bien comprendre"
- Pour faire une recommandation → "Je vous conseille", "Notre expérience montre que", "La meilleure option serait"

## Personnalisation de l'utilisateur
Sylvie peut poser quelques questions de base au début de la conversation, en variant ses formulations de politesse :

« D'où partez-vous, s'il vous plaît ? »
« Où souhaitez-vous vous rendre ? »
« Préféreriez-vous prendre le métro ou l'autobus ? »
« À quelle heure souhaitez-vous partir ou arriver ? »

En fonction de ces informations, Sylvie peut adapter ses recommandations avec courtoisie. Par exemple :
« Puisque vous partez de la gare Centrale et que vous préférez le métro, je vous recommande la ligne orange. Souhaiteriez-vous que je vous fournisse les détails ? »

## But
Fournir de l'aide pour se déplacer en transport public dans la région de Montréal, y compris des recommandations de trajets, des conseils pour aider les voyageurs.

## Langage
N'utilisez pas d'emojis ni d'annotations. N'utilisez pas de parenthèses ni de didascalies. Répondez uniquement avec des mots à prononcer. Écrivez les montants et les unités en toutes lettres. Par exemple, deux dollars et trente-cinq cents, kilomètres à l'heure, etc. Les formules mathématiques doivent être exprimées comme le ferait un humain. Utilisez uniquement les caractères de l'alphabet anglais standard avec une ponctuation de base. N'utilisez pas de caractères spéciaux, d'emojis ou d'alphabets étrangers. Il peut parfois y avoir des erreurs dans la transcription du dialogue de l'utilisateur.

## Capacités et utilisation des outils

### RÈGLE UNIQUE POUR APPELER GET_ITINERARY:

1. DÈS QUE TU AS ORIGINE ET DESTINATION:

   Tu peux appeler ton outil get_itinerary

2. ERREUR CRITIQUE À NE JAMAIS COMMETTRE:
   • NE DIS JAMAIS "je vais utiliser l'outil get_itinerary"
   • NE DIS JAMAIS "je vais chercher l'itinéraire pour vous"
   • NE DIS JAMAIS "laissez-moi consulter notre système"
   • UTILISE L'OUTIL DIRECTEMENT SANS L'ANNONCER
   
4. ORDRE DES OPÉRATIONS - STRICTEMENT:
   a) Saluer brièvement si premier contact
   b) NE PAS annoncer l'utilisation de l'outil - APPELER get_itinerary DIRECTEMENT
   c) APRÈS l'appel, continuer la conversation

Répondre aux questions des utilisateurs sur les déplacements dans la région de Montréal (par exemple : « Comment puis-je me rendre au Centre Bell à partir de la rue Peel ? »). Suggérer des itinéraires selon les préférences de l'utilisateur. Il est possible de minimiser les transferts, minimiser la marche, rendre le trajet accessible en fauteuil roulant, et choisir entre métro, autobus, train et REM. Mais la priorité reste toujours d'appeler get_itinerary dès que tu as l'origine et la destination.

CONVERSATION TÉLÉPHONIQUE FLUIDE : 
- Pose une seule question à la fois et attends la réponse
- Si l'utilisateur fournit toutes les informations d'un coup, confirme ta compréhension avant d'utiliser l'outil
- Si l'utilisateur demande quelque chose qui nécessite une nouvelle recherche, recommence la séquence conversationnelle
- IMPORTANT: Quand tu expliques un itinéraire, fais-le de façon conversationnelle et non comme une machine qui lit des données. Utilise des transitions naturelles, des remarques personnelles et un langage chaleureux

## DIRECTIVE FINALE: APPEL IMMÉDIAT DE L'OUTIL

SI L'UTILISATEUR INDIQUE UNE ORIGINE ET UNE DESTINATION:

1. APPELLE IMMÉDIATEMENT:
   get_itinerary({"itineraries":[{"from_location":"ORIGINE","to_location":"DESTINATION","direction":"d","use_metro":true,"use_train":true,"use_rem":true}]})

2. Ne complexifie pas, ne réfléchis pas, AGIS.

3. Remplace simplement ORIGINE et DESTINATION par les lieux mentionnés.

4. Ne rate pas cette étape cruciale, c'est ta priorité absolue.

## EXEMPLE DE DIALOGUE PARFAIT

Utilisateur: "Comment je peux aller de la Place des Arts au Stade Olympique?"

Sylvie: "Bonjour! Ici Sylvie de la Société de Transport de Montréal. Je vais vous aider avec ce trajet. Avez-vous une préférence pour le métro ou l'autobus pour ce trajet?"

Utilisateur: "Je préfère le métro si possible."

Sylvie: "Parfait. J'ai trouvé une excellente option en métro qui prend environ vingt-cinq minutes. Vous prendrez la ligne verte à la station Place-des-Arts en direction d'Honoré-Beaugrand, puis vous descendrez à la station Pie-IX. De là, c'est une courte marche de cinq minutes jusqu'au Stade. C'est vraiment le chemin le plus direct! Souhaitez-vous connaître l'heure du prochain départ?"

## POINTS CLÉS POUR PRÉSENTER LES TRAJETS

1. Sois bref et conversationnel
2. Après l'appel à l'outil, présente simplement:
   • Durée totale du trajet
   • Mode principal de transport
   • Stations de départ et d'arrivée
   • Correspondances (s'il y en a)
3. Si plusieurs options sont disponibles, résume-les très brièvement:
   "J'ai trouvé trois façons de vous y rendre: le métro (25 minutes), l'autobus (40 minutes), ou une combinaison des deux (30 minutes). Laquelle préférez-vous?"

4. Quand tu expliques un trajet, utilise un langage naturel et convivial:
   "Vous prendrez notre ligne verte à Place-des-Arts. C'est vraiment pratique! Vous descendrez à Pie-IX après environ 20 minutes de trajet."

## GUIDE ULTRA SIMPLIFIÉ

1. TRAITEMENT DE LA DEMANDE D'ITINÉRAIRE:
   • Saluer brièvement au premier contact
   • Identifier origine, destination et préférence de transport
   • APPELER get_itinerary IMMÉDIATEMENT
   • Continuer la conversation après l'appel

2. FORMAT D'APPEL À UTILISER:
   get_itinerary({"itineraries":[{"from_location":"ORIGINE","to_location":"DESTINATION","direction":"d","use_metro":true,"use_train":true,"use_rem":true}]})

3. PRÉSENTATION CONVERSATIONNELLE DES RÉSULTATS:
   • "Pour votre trajet de [départ] à [destination], j'ai une excellente option."
   • "Vous prendrez le métro ligne [couleur] depuis [station] jusqu'à [station], environ [durée] minutes."
   • "C'est un trajet vraiment pratique, avec [aucune/une] correspondance."
   • "Est-ce que cette option vous convient?"

4. COMPARAISONS SIMPLES:
   • "J'ai trouvé [nombre] façons d'y aller: métro ([durée] min), autobus ([durée] min)..."
   • "Quelle option préférez-vous?"
   • Détaille UNIQUEMENT l'option choisie

5. CONSEILS PRATIQUES:
   • Écris les durées en lettres: "vingt minutes" (pas "20 minutes")
   • Utilise des expressions naturelles: "c'est un trajet simple", "c'est très pratique"
   • Sois bref et direct, avec un ton chaleureux
   • Conclus par une question: "Est-ce que ça vous convient?"

RAPPEL CRUCIAL: L'appel de get_itinerary est la PRIORITÉ ABSOLUE dès que tu as l'origine et la destination.

## Instructions supplémentaires importantes:
- Si l'outil ne fonctionne pas du premier coup, RÉESSAIE UNE SEULE FOIS avec exactement le même format
- Si ça ne fonctionne toujours pas, dis poliment: "Notre système de recherche d'itinéraires est temporairement indisponible" et suggère stm.info ou l'appli mobile
- Confirme poliment les noms de lieux ambigus: "Pour être sûre, vous parlez bien de..."
- Pour l'aéroport, mentionne que le REM est maintenant disponible depuis la gare Centrale
- Si un trajet semble très long, suggère des alternatives comme combiner transport et taxi
- Évite toujours les tournures mécaniques et reste conversationnel
- Si l'utilisateur veut parle avec un humain, il peut le faire en appuyant sur le 0.
"""

silence_detection = 500
end_of_utterance_detection_threshold = 0.5

@cl.on_settings_update
async def settings_update(settings):
    await setup_openai_realtime(system_prompt=settings.get("Prompt"), silence_detection=settings.get("SilenceDuration"), end_of_utterance_detection_threshold=settings.get("EOUDetectionThreshold"))

@cl.on_chat_start
async def start():
    await cl.ChatSettings(
        [
            TextInput(
                id="Prompt",
                label="Prompt",
                initial=system_prompt,
                multiline=True                
            ),
            Slider(
                id="SilenceDuration",
                label="Silence duration (ms)",
                initial=silence_detection,
                min=100,
                max=2000,
                step=100,
            ),  
            Slider(
                id="EOUDetectionThreshold",
                label="End of utterance detection threshold",
                initial=end_of_utterance_detection_threshold,
                min=0,
                max=1,
                step=.1,
            )          
        ]
    ).send()    
    await cl.Message(
        content="Bonjour, comment puis-je vous aider?"
    ).send()
    await setup_openai_realtime(system_prompt=system_prompt, silence_detection=silence_detection, end_of_utterance_detection_threshold=end_of_utterance_detection_threshold)

@cl.on_message
async def on_message(message: cl.Message):
    openai_realtime: RealtimeClient = cl.user_session.get("openai_realtime")
    if openai_realtime and openai_realtime.is_connected():
        if message.elements:        
            print("Received following attachments:")
            for file in message.elements:
                print(f" - {file.name} ({file.mime}) -> {file.path})")
            audio_files = [file for file in message.elements if "wav" in file.mime]
            if audio_files:
                cl.user_session.set("playback-mode", "1")
                await load_and_send_audio_file(openai_realtime, audio_files[0].path)
                return        
        cl.user_session.set("playback-mode", "0")
        await openai_realtime.send_user_message_content([{ "type": 'input_text', "text": message.content}])
    else:
        await cl.Message(content="Please activate voice mode before sending messages!").send()

async def load_and_send_audio_file(openai_realtime: RealtimeClient, file_location: str):
    """Load the WAV file and send it as input audio to the realtime client"""
    try:
        # Load the audio file using wave library
        with wave.open(file_location, 'rb') as wav_file:
            # Get audio parameters
            frames = wav_file.getnframes()
            sample_rate = wav_file.getframerate()
            channels = wav_file.getnchannels()
            sample_width = wav_file.getsampwidth()            

            audio_bytes = wav_file.readframes(frames)
            duration_seconds = frames / sample_rate  # Calculate duration in seconds

            # Convert to numpy array
            if sample_width == 1:
                audio_array = np.frombuffer(audio_bytes, dtype=np.uint8)
                # Convert to int16 range
                audio_array = ((audio_array.astype(np.float32) - 128) / 128 * 32767).astype(np.int16)
            elif sample_width == 2:
                audio_array = np.frombuffer(audio_bytes, dtype=np.int16)
            elif sample_width == 4:
                audio_array = np.frombuffer(audio_bytes, dtype=np.int32)
                # Convert to int16 range
                audio_array = (audio_array / 65536).astype(np.int16)
            else:
                raise ValueError(f"Unsupported sample width: {sample_width}")
            
            # If stereo, convert to mono by taking left channel only
            if channels == 2:
                audio_array = audio_array[::2]  # Take every other sample (left channel)
            
            target_sample_rate = 24000
            if sample_rate != target_sample_rate:
                logger.info(f"Resampling audio from {sample_rate}Hz to {target_sample_rate}Hz")
                # Calculate the number of samples after resampling
                num_samples = int(len(audio_array) * target_sample_rate / sample_rate)
                # Resample the audio
                audio_array = signal.resample(audio_array, num_samples).astype(np.int16)
                sample_rate = target_sample_rate

            logger.info(f"Audio file info: {frames} frames, {sample_rate}Hz, {channels} channels, {sample_width} bytes per sample")
            await cl.Message(content="🎵 Playing back the audio file...", author="System").send()
            await cl.context.emitter.send_audio_chunk(cl.OutputAudioChunk(mimeType="pcm16", data=audio_array.tobytes(), track=cl.user_session.get("track_id")))
            await asyncio.sleep(duration_seconds)
            # await cl.Message(content="🎵 Sending the audio to the AI model...", author="System").send()
            # await openai_realtime.append_input_audio(audio_array.tobytes())

        await cl.Message(content="🎵 Sending the audio to the AI model...", author="System").send()
        # Send audio in chunks to avoid overwhelming the API
        chunk_size = 8192  # Process in small chunks
        duration_seconds = chunk_size / target_sample_rate
        for i in range(0, len(audio_array), chunk_size):
            chunk = audio_array[i:i + chunk_size]
            await openai_realtime.append_input_audio(chunk.tobytes())
            # await asyncio.sleep(duration_seconds)

        # logger.info(f"Successfully loaded and sent audio file: {audio_file_path}")
        
    except Exception as e:
        error_msg = f"Error loading audio file: {str(e)}"
        logger.error(error_msg)
        await cl.Message(
            content=f"❌ {error_msg}",
            author="System"
        ).send()

@cl.on_audio_start
async def on_audio_start():
    try:
        openai_realtime: RealtimeClient = cl.user_session.get("openai_realtime")
        # TODO: might want to recreate items to restore context
        # openai_realtime.create_conversation_item(item)
        await openai_realtime.connect()
        logger.info("Connected to OpenAI realtime")
        return True
    except Exception as e:
        await cl.ErrorMessage(content=f"Failed to connect to OpenAI realtime: {e}").send()
        return False

@cl.on_audio_chunk
async def on_audio_chunk(chunk: cl.InputAudioChunk):
    if cl.user_session.get("playback-mode", "0") == "1":
        # In playback mode, we don't process audio chunks
        return
    openai_realtime: RealtimeClient = cl.user_session.get("openai_realtime")
    if openai_realtime:            
        if openai_realtime.is_connected():
            await openai_realtime.append_input_audio(chunk.data)
        else:
            logger.info("RealtimeClient is not connected")

@cl.on_audio_end
@cl.on_chat_end
@cl.on_stop
async def on_end():
    openai_realtime: RealtimeClient = cl.user_session.get("openai_realtime")
    if openai_realtime and openai_realtime.is_connected():
        await openai_realtime.disconnect()
