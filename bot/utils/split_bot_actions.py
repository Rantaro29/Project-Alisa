import json
from typing import List, Dict

class BotActionParser:
    @staticmethod
    def parse_and_sort(response: str) -> List[Dict]:
        """
        Парсит JSON-ответ GPT и возвращает отсортированные действия
        :param response: JSON-строка с ответом GPT
        :return: Список действий в порядке [react, reply, send]
        """
        try:
            data = json.loads(response)
            actions = {'react': [], 'reply': [], 'send': []}
            
            for action in data.get('actions', []):
                if action['action'] == 'react' and all(k in action for k in ['message_id', 'emoji']):
                    actions['react'].append(action)
                elif action['action'] == 'reply' and all(k in action for k in ['message_id', 'text']):
                    actions['reply'].append(action)
                elif action['action'] == 'send' and 'text' in action:
                    actions['send'].append(action)
            
            return actions['react'] + actions['reply'] + actions['send']
            
        except (json.JSONDecodeError, AttributeError, KeyError):
            return []