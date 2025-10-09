import pandas as pd
import sqlite3

class CreateBarChartRaceData:
    def __init__(self, file_part):
        self.file_part = file_part
    def create_cumulative_votes_by_time_candidate(self):
        con = sqlite3.connect(f'{self.file_part}taiwan_presidential_election_2024.db')
        sql_query = '''
        select pp.county ,
                    pp.polling_place ,
                    c.candidate ,
                    sum(v.votes ) sum_votes
        from votes v 
        join polling_places pp 
            on pp.polling_place_id = v.polling_place_id 
        join candidates c 
        on c.candidate_id = v.candidate_id 
        group by pp.county ,
                        pp.polling_place ,
                    c.candidate 
        '''
        votes_by_county_polling_place_candidate = pd.read_sql(sql_query, con=con)
        con.close()
        votes_collected = pd.read_excel(f'{self.file_part}113全國投開票所完成時間.xlsx', skiprows=[0, 1, 2])
        votes_collected.columns = ["county", "town", "polling_place", "collected_at", "number_of_voters"]
        merge_list = ['county', 'polling_place']
        merge_df = votes_by_county_polling_place_candidate.merge(votes_collected, right_on=merge_list, left_on=merge_list, how='left')

        # 確保每個時間點上只有一筆資料(sum_votes)
        votes_by_collected_at_candidate = merge_df[['collected_at', 'candidate', 'sum_votes']].groupby(['collected_at', 'candidate']).sum().reset_index()

        # 轉西元年
        votes_by_collected_at_candidate['collected_at'] = votes_by_collected_at_candidate['collected_at'].str.replace('113/01/13', '2024-01-13')
        votes_by_collected_at_candidate['collected_at'] = pd.to_datetime(votes_by_collected_at_candidate['collected_at'])

        # 日期排序，確保 cumsum() 累加順序正確。
        votes_by_collected_at_candidate = votes_by_collected_at_candidate.sort_values(by='collected_at').reset_index(drop=True)

        # cumsum() 使用 候選人(candidate) 累加資料。是按照索引（index）的順序累加的。
        votes_by_collected_at_candidate['cumulative_sum_votes'] = votes_by_collected_at_candidate.groupby(['candidate'])['sum_votes'].cumsum() 

        return votes_by_collected_at_candidate
    
    def create_covid_19_confirmed(self):
        # 讀取資料
        con = sqlite3.connect(f'{self.file_part}COVID_19.db')

        # 2020-12-31 以前的資料比較有變化，能更好的觀察。
        sql_query = '''
        select ts.reported_on ,
                    ts.country ,
                    ts.confirmed 
        from time_series ts 
        where ts.reported_on <= '2020-12-31'
        '''
        covid_19_confirmed = pd.read_sql(sql_query, con=con)
        con.close()

        # nlargest(10) 找出每日 confirmed 前10 的 index。
        nlargest_index = covid_19_confirmed.groupby("reported_on")["confirmed"].nlargest(10).reset_index()["level_1"].values

        # 以 nlargest_index 為目錄讀重新排序 covid_19_confirmed 資料。
        covid_19_confirmed = covid_19_confirmed.loc[nlargest_index, :].reset_index(drop=True)
        return covid_19_confirmed
    