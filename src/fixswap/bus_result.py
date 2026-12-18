"""Validate URI Bus envelopes while supporting internal bare results."""
def unwrap(response):
    if isinstance(response, dict) and ('ok' in response or 'schema' in response and response['schema']=='uritime.uribus/v1'):
        if response.get('ok') is not True or response.get('status')!='succeeded' or 'result' not in response:
            raise RuntimeError('URI Bus operation failed: '+str(response.get('status','unknown')))
        return response['result']
    return response
