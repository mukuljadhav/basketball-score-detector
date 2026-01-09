class TemporalValidator:
    def __init__(self, window_size=5):
        self.window_size = window_size
    
    def validate_and_smooth(self, score_history):
        """
        Apply temporal consistency rules to smooth noisy readings
        """
        validated = []
        
        for i, current in enumerate(score_history):
            if not current.get('scoreboard_visible', True):
                if validated:
                    validated.append(validated[-1].copy())
                    validated[-1]['timestamp'] = current['timestamp']
                    validated[-1]['interpolated'] = True
                else:
                    validated.append(current)
                continue
            
            if i > 0:
                previous = validated[-1] if validated else None
                current_validated = self._validate_against_previous(current, previous)
            else:
                current_validated = current
            
            if current.get('confidence') == 'low' and i >= self.window_size:
                current_validated = self._majority_vote_in_window(
                    score_history[max(0, i-self.window_size):i+1]
                )
            
            validated.append(current_validated)
        
        return validated
    
    def _validate_against_previous(self, current, previous):
        """Validate current reading against previous state"""
        if not previous:
            return current
        
        validated = current.copy()
        
        for team in ['team_a_score', 'team_b_score']:
            curr_score = current.get(team)
            prev_score = previous.get(team)
            
            if curr_score is not None and prev_score is not None:
                if curr_score < prev_score:
                    validated[team] = prev_score
                    validated['confidence'] = 'low'
                    validated['notes'] = validated.get('notes', '') + f" | {team} decreased, using previous value"
        
        curr_clock = self._parse_clock(current.get('game_clock'))
        prev_clock = self._parse_clock(previous.get('game_clock'))
        
        if curr_clock and prev_clock:
            if curr_clock > prev_clock + 5:
                if current.get('period') == previous.get('period'):
                    validated['game_clock'] = previous['game_clock']
                    validated['notes'] = validated.get('notes', '') + " | Clock increased in same period, using previous"
        
        return validated
    
    def _parse_clock(self, clock_str):
        """Convert MM:SS to seconds"""
        if not clock_str or clock_str == 'null':
            return None
        try:
            parts = str(clock_str).split(':')
            return int(parts[0]) * 60 + int(parts[1])
        except:
            return None
    
    def _majority_vote_in_window(self, window):
        """Use majority voting for low-confidence readings"""
        from collections import Counter
        
        scores_a = [w['team_a_score'] for w in window if w.get('team_a_score') is not None]
        scores_b = [w['team_b_score'] for w in window if w.get('team_b_score') is not None]
        
        if scores_a and scores_b:
            most_common_a = Counter(scores_a).most_common(1)[0][0]
            most_common_b = Counter(scores_b).most_common(1)[0][0]
            
            result = window[-1].copy()
            result['team_a_score'] = most_common_a
            result['team_b_score'] = most_common_b
            result['smoothed'] = True
            return result
        
        return window[-1]
